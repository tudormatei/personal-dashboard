from typing import Annotated, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, status

from ...constants.bank import MIN_RECURRING_PAYMENTS
from ...utils.validation import validate_iso_date
from ...services.bank import (
    UnsupportedStatementError,
    compute_categories_pie,
    compute_recurring_transactions,
    get_bank_coverage,
    get_bank_transactions,
    get_distinct_banks,
    get_full_summary,
    process_bank_files,
)
from ...services.prices import PriceServiceError
from ...schemas.coverage import ImportCoverage
from ...schemas.bank import (
    BankFilters,
    BanksResponse,
    CategoriesPieResponse,
    RecurringResponse,
    SummaryResponse,
    TransactionsResponse,
    UploadResponse,
)


router = APIRouter(prefix="/bank")


def read_filters(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    bank: Optional[str] = None,
    category: Optional[str] = None,
    subcategory: Optional[str] = None,
    description: Optional[str] = None,
) -> BankFilters:
    validate_iso_date(start_date, "start_date")
    validate_iso_date(end_date, "end_date")

    return BankFilters(
        start_date=start_date,
        end_date=end_date,
        bank=bank,
        category=category,
        subcategory=subcategory,
        description=description,
    )


Filters = Annotated[BankFilters, Depends(read_filters)]


@router.post("/", status_code=status.HTTP_201_CREATED)
def upload_bank(files: List[UploadFile] = File(...)) -> UploadResponse:
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No files uploaded",
        )

    results = []
    for file in files:
        contents = file.file.read()
        if not contents:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File '{file.filename}' is empty",
            )

        results.append(
            {
                "filename": file.filename,
                "contents": contents,
                "size": len(contents),
            }
        )

    try:
        return process_bank_files(results)
    except UnsupportedStatementError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except PriceServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(e),
        )


@router.get("/coverage")
def bank_coverage() -> List[ImportCoverage]:
    return get_bank_coverage()


@router.get("/transactions")
def get_transactions(
    filters: Filters,
    order: str = "asc",
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
) -> TransactionsResponse | None:
    return get_bank_transactions(filters, order=order, page=page, page_size=page_size)


@router.get("/")
def get_available() -> BanksResponse:
    return get_distinct_banks()


@router.get("/summary")
def summary(
    filters: Filters, aggregate_days: Optional[int] = None
) -> SummaryResponse | None:
    return get_full_summary(filters, aggregate_days)


@router.get("/categories-pie")
def get_categories_pie(filters: Filters) -> CategoriesPieResponse | None:
    return compute_categories_pie(filters)


@router.get("/recurring")
def get_recurring_transactions(
    filters: Filters,
    min_occurrences: int = Query(MIN_RECURRING_PAYMENTS, ge=2),
) -> RecurringResponse:
    return compute_recurring_transactions(filters, min_occurrences)
