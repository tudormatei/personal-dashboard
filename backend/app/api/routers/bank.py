from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query, UploadFile, File, status

from ...constants.bank import MIN_RECURRING_PAYMENTS
from ...utils.validation import validate_iso_date
from ...services.bank import (
    UnsupportedStatementError,
    compute_categories_pie,
    compute_recurring_transactions,
    compute_top_categories,
    get_bank_coverage,
    get_bank_transactions,
    get_distinct_banks,
    get_full_summary,
    process_bank_files,
)
from ...services.prices import PriceServiceError
from ...schemas.coverage import ImportCoverage
from ...schemas.bank import (
    BanksResponse,
    CategoriesPieResponse,
    RecurringResponse,
    SummaryResponse,
    TopCategoriesResponse,
    TransactionsResponse,
    UploadResponse,
)


router = APIRouter(prefix="/bank")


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
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    bank: Optional[str] = None,
    description: Optional[str] = None,
    order: str = "asc",
    category: Optional[str] = None,
    subcategory: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
) -> TransactionsResponse | None:
    validate_iso_date(start_date, "start_date")
    validate_iso_date(end_date, "end_date")

    return get_bank_transactions(
        start_date=start_date,
        end_date=end_date,
        bank=bank,
        description=description,
        order=order,
        category=category,
        subcategory=subcategory,
        page=page,
        page_size=page_size,
    )


@router.get("/")
def get_available() -> BanksResponse:
    return get_distinct_banks()


@router.get("/summary")
def summary(
    aggregate_days: Optional[int] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> SummaryResponse | None:
    validate_iso_date(start_date, "start_date")
    validate_iso_date(end_date, "end_date")

    return get_full_summary(aggregate_days, start_date, end_date)


@router.get("/categories-pie")
def get_categories_pie(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    bank: Optional[str] = None,
) -> CategoriesPieResponse | None:
    validate_iso_date(start_date, "start_date")
    validate_iso_date(end_date, "end_date")

    return compute_categories_pie(start_date, end_date, bank)


@router.get("/top-categories")
def get_top_categories(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    bank: Optional[str] = None,
) -> TopCategoriesResponse | None:
    validate_iso_date(start_date, "start_date")
    validate_iso_date(end_date, "end_date")

    return compute_top_categories(start_date, end_date, bank)


@router.get("/recurring")
def get_recurring_transactions(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    bank: Optional[str] = None,
    min_occurrences: int = Query(MIN_RECURRING_PAYMENTS, ge=2),
) -> RecurringResponse | None:
    validate_iso_date(start_date, "start_date")
    validate_iso_date(end_date, "end_date")

    return compute_recurring_transactions(start_date, end_date, bank, min_occurrences)
