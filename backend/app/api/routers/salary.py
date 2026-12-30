from typing import List

from fastapi import APIRouter, HTTPException, Response, status

from ...schemas.salary import (
    BudgetMonthListItem,
    CreateExpenseRequest,
    CreateMonthRequest,
    ExpenseResponse,
    SalaryStateResponse,
    UpdateExpenseRequest,
    UpdateMonthRequest,
)
from ...services.salary import (
    create_salary_expense,
    create_salary_month,
    get_current_salary_month,
    get_salary_month_by_id,
    get_salary_month_history,
    remove_salary_expense,
    remove_salary_month,
    update_salary_expense,
    update_salary_month,
)

router = APIRouter(prefix="/salary", tags=["salary"])


@router.post(
    "/month",
    response_model=SalaryStateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_budget_month(
    payload: CreateMonthRequest,
) -> SalaryStateResponse:
    try:
        return create_salary_month(payload)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.put(
    "/month/{month_id}",
    response_model=SalaryStateResponse,
)
def update_budget_month(
    month_id: int,
    payload: UpdateMonthRequest,
) -> SalaryStateResponse:
    try:
        month = update_salary_month(month_id, payload)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    if not month:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Only the active month can be edited",
        )

    return month


@router.get(
    "/month/current",
    response_model=SalaryStateResponse,
)
def get_current_budget_month() -> SalaryStateResponse:
    month = get_current_salary_month()

    if not month:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active month found",
        )

    return month


@router.delete(
    "/month/{month_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_budget_month(month_id: int) -> Response:
    deleted = remove_salary_month(month_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Month not found",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/month/{month_id}",
    response_model=SalaryStateResponse,
)
def get_budget_month(
    month_id: int,
) -> SalaryStateResponse:
    month = get_salary_month_by_id(month_id)

    if not month:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Month not found",
        )

    return month


@router.get(
    "/months",
    response_model=List[BudgetMonthListItem],
)
def get_budget_month_history() -> List[BudgetMonthListItem]:
    return get_salary_month_history()


@router.post(
    "/categories/{category_id}/expenses",
    response_model=ExpenseResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_budget_expense(
    category_id: int,
    payload: CreateExpenseRequest,
) -> ExpenseResponse:
    try:
        expense = create_salary_expense(category_id, payload)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    if not expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )

    return expense


@router.put(
    "/expenses/{expense_id}",
    response_model=ExpenseResponse,
)
def update_budget_expense(
    expense_id: int,
    payload: UpdateExpenseRequest,
) -> ExpenseResponse:
    try:
        expense = update_salary_expense(expense_id, payload)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    if not expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found",
        )

    return expense


@router.delete(
    "/expenses/{expense_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_budget_expense(expense_id: int) -> Response:
    deleted = remove_salary_expense(expense_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
