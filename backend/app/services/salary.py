from datetime import date, datetime
from typing import Optional

from ..repositories.salary import (
    create_expense,
    delete_expense,
    delete_month,
    fetch_categories,
    fetch_category,
    fetch_current_month,
    fetch_expense,
    fetch_expenses,
    fetch_latest_month,
    fetch_month_by_id,
    fetch_month_history,
    start_month,
    update_expense,
    update_month,
)
from ..constants.salary import DEFAULT_CURRENCY, DEFAULT_SALARY
from ..schemas.salary import (
    BudgetCategoryResponse,
    BudgetMonthListItem,
    CreateExpenseRequest,
    CreateMonthRequest,
    ExpenseResponse,
    SalaryStateResponse,
    UpdateExpenseRequest,
    UpdateMonthRequest,
)


def build_month_response(month_row: dict) -> BudgetMonthListItem:
    return BudgetMonthListItem(
        id=month_row["id"],
        label=month_row["label"],
        salary=month_row["salary"],
        currency=month_row["currency"],
        is_current=bool(month_row["is_current"]),
        total_spent=month_row["total_spent"],
    )


def build_category_response(category_row: dict) -> BudgetCategoryResponse:
    return BudgetCategoryResponse(
        id=category_row["id"],
        name=category_row["name"],
        percentage=category_row["percentage"],
        allocated=category_row["allocated"],
        spent=category_row["spent"],
    )


def build_expense_response(expense_row: dict) -> ExpenseResponse:
    return ExpenseResponse(
        id=expense_row["id"],
        categoryId=expense_row["categoryId"],
        categoryName=expense_row["categoryName"],
        amount=expense_row["amount"],
        date=expense_row["date"],
    )


def build_salary_state(month_row: dict) -> SalaryStateResponse:
    categories = fetch_categories(month_row["id"])
    expenses = fetch_expenses(month_row["id"])

    total_spent = sum(category["spent"] for category in categories)

    return SalaryStateResponse(
        month=build_month_response({**month_row, "total_spent": total_spent}),
        categories=[build_category_response(category) for category in categories],
        expenses=[build_expense_response(expense) for expense in expenses],
    )


def validate_label(label: str, month_id: Optional[int] = None) -> None:
    if any(
        month["id"] != month_id and month["label"].casefold() == label.casefold()
        for month in fetch_month_history()
    ):
        raise ValueError(f"{label} already exists")


def calculate_allocation(salary: float, percentage: float) -> float:
    return round(salary * percentage / 100, 2)


def create_salary_month(payload: CreateMonthRequest) -> SalaryStateResponse:
    validate_label(payload.label)

    latest = fetch_latest_month()
    budgeted = fetch_latest_month(with_categories=True)
    salary = latest["salary"] if latest else DEFAULT_SALARY

    month_id = start_month(
        label=payload.label,
        salary=salary,
        currency=latest["currency"] if latest else DEFAULT_CURRENCY,
        categories=[
            {**c, "allocated": calculate_allocation(salary, c["percentage"])}
            for c in (fetch_categories(budgeted["id"]) if budgeted else [])
        ],
    )

    return build_salary_state(fetch_month_by_id(month_id))


def update_salary_month(
    month_id: int,
    payload: UpdateMonthRequest,
) -> Optional[SalaryStateResponse]:
    month = fetch_current_month()

    if not month or month["id"] != month_id:
        return None

    validate_label(payload.label, month_id)

    total = round(sum(c.percentage for c in payload.categories), 2)
    if total > 100:
        raise ValueError(f"Total allocation would be {total:g}%, exceeds 100%")

    names = [c.name.casefold() for c in payload.categories]
    if len(set(names)) != len(names):
        raise ValueError("Category names must be unique")

    existing_ids = {c["id"] for c in fetch_categories(month_id)}
    kept_ids = [c.id for c in payload.categories if c.id is not None]
    if len(set(kept_ids)) != len(kept_ids) or not existing_ids.issuperset(kept_ids):
        raise ValueError("The categories changed since you opened them, reload the page")

    update_month(
        month_id=month_id,
        label=payload.label,
        salary=payload.salary,
        currency=payload.currency,
        categories=[
            {
                **c.model_dump(),
                "allocated": calculate_allocation(payload.salary, c.percentage),
            }
            for c in payload.categories
        ],
    )

    return build_salary_state(fetch_month_by_id(month_id))


def get_current_salary_month() -> Optional[SalaryStateResponse]:
    month = fetch_current_month()

    if not month:
        return None

    return build_salary_state(month)


def get_salary_month_by_id(
    month_id: int,
) -> Optional[SalaryStateResponse]:
    month = fetch_month_by_id(month_id)

    if not month:
        return None

    return build_salary_state(month)


def get_salary_month_history() -> list[BudgetMonthListItem]:
    months = fetch_month_history()

    return [build_month_response(month) for month in months]


def remove_salary_month(month_id: int) -> bool:
    return delete_month(month_id)


def build_expense_date(day: date, previous: Optional[str] = None) -> str:
    now = datetime.now()
    if day > now.date():
        raise ValueError("The date can't be in the future")

    time = datetime.fromisoformat(previous).time() if previous else now.time()
    return datetime.combine(day, time).isoformat()


def create_salary_expense(
    category_id: int,
    payload: CreateExpenseRequest,
) -> Optional[ExpenseResponse]:
    if not fetch_category(category_id):
        return None

    expense_id = create_expense(
        category_id=category_id,
        amount=payload.amount,
        created_at=build_expense_date(payload.expense_date or date.today()),
    )

    return build_expense_response(fetch_expense(expense_id))


def update_salary_expense(
    expense_id: int,
    payload: UpdateExpenseRequest,
) -> Optional[ExpenseResponse]:
    expense = fetch_expense(expense_id)

    if not expense:
        return None

    category = fetch_category(payload.category_id)
    if not category or category["month_id"] != expense["month_id"]:
        raise ValueError("Pick a category from the same month")

    update_expense(
        expense_id=expense_id,
        category_id=payload.category_id,
        amount=payload.amount,
        created_at=build_expense_date(payload.expense_date, expense["date"]),
    )

    return build_expense_response(fetch_expense(expense_id))


def remove_salary_expense(expense_id: int) -> bool:
    expense = fetch_expense(expense_id)

    if not expense:
        return False

    delete_expense(expense_id, expense["categoryId"])
    return True
