from contextlib import contextmanager
from typing import List, Optional
from fastapi import (
    APIRouter,
    BackgroundTasks,
    File,
    HTTPException,
    UploadFile,
    status,
)
from uuid import uuid4

from ...utils.validation import validate_iso_date
from ...schemas.coverage import ImportCoverage
from ...schemas.investments import (
    Broker,
    FinancialReport,
    InvestmentsOverview,
    MonteCarloRequest,
    MonteCarloResponse,
    XtbUploadResponse,
)
from ...services.investments import (
    FlexReportError,
    request_full_period,
    run_monte_carlo_simulation,
)
from ...services.overview import get_investments_overview
from ...services.prices import PriceServiceError
from ...services.xtb import (
    InvalidXtbExportError,
    NoXtbDataError,
    get_xtb_coverage,
    request_xtb_period,
)
from ...services.xtb_import import process_xtb_file

router = APIRouter(prefix="/investments")

jobs = {}
MAX_STORED_JOBS = 20


@contextmanager
def broker_errors():
    try:
        yield
    except NoXtbDataError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except (FlexReportError, PriceServiceError) as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(e),
        )


def validate_period(start_date: Optional[str], end_date: Optional[str]):
    validate_iso_date(start_date, "start_date")
    validate_iso_date(end_date, "end_date")

    if bool(start_date) != bool(end_date):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="start_date and end_date must be used together",
        )


@router.get("/")
async def get_financial_data(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    broker: Broker = "ibkr",
) -> FinancialReport | None:
    validate_period(start_date, end_date)

    with broker_errors():
        if broker == "xtb":
            return await request_xtb_period(start_date, end_date)
        return await request_full_period(start_date, end_date)


@router.get("/overview")
async def get_overview(
    start_date: Optional[str] = None, end_date: Optional[str] = None
) -> InvestmentsOverview | None:
    validate_period(start_date, end_date)

    with broker_errors():
        return await get_investments_overview(start_date, end_date)


@router.post("/xtb", status_code=status.HTTP_201_CREATED)
def upload_xtb(file: UploadFile = File(...)) -> XtbUploadResponse:
    if not file.size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty",
        )

    try:
        return process_xtb_file(file.file)
    except InvalidXtbExportError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get("/coverage")
def investments_coverage() -> List[ImportCoverage]:
    return get_xtb_coverage()


def monte_carlo_task(
    job_id,
    start_value,
    twr_series,
    monthly_deposit,
    monthly_withdrawal,
    days_ahead,
    sims,
    target_value,
):
    try:
        result = run_monte_carlo_simulation(
            start_value,
            twr_series,
            monthly_deposit=monthly_deposit,
            monthly_withdrawal=monthly_withdrawal,
            days_ahead=days_ahead,
            sims=sims,
            target_value=target_value,
        )
    except Exception:
        jobs[job_id] = {"status": "failed"}
        raise

    jobs[job_id] = {"status": "finished", "result": result}


@router.post("/monte-carlo-simulations", status_code=status.HTTP_202_ACCEPTED)
async def start_monte_carlo_simulation(
    request: MonteCarloRequest, background_tasks: BackgroundTasks
) -> MonteCarloResponse:
    while len(jobs) >= MAX_STORED_JOBS:
        jobs.pop(next(iter(jobs)))

    job_id = str(uuid4())
    jobs[job_id] = {"status": "running"}

    background_tasks.add_task(
        monte_carlo_task,
        job_id,
        request.start_value,
        [point.model_dump() for point in request.twr_series],
        request.monthly_deposit,
        request.monthly_withdrawal,
        request.days_ahead,
        request.sims,
        request.target_value,
    )

    return {"job_id": job_id, "status": "running"}


@router.get("/monte-carlo-simulations/{job_id}")
async def get_monte_carlo_simulation_result(job_id: str) -> MonteCarloResponse:
    if job_id not in jobs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Job ID not found"
        )

    return {"job_id": job_id, **jobs[job_id]}
