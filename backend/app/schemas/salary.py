from datetime import date, datetime
from typing import Annotated, List, Optional

from pydantic import BaseModel, Field, StringConstraints

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)
]
Currency = Annotated[
    str, StringConstraints(to_upper=True, pattern=r"^[A-Za-z]{3}$")
]


class ExpenseResponse(BaseModel):
    id: int
    categoryId: int
    categoryName: str
    amount: float
    date: datetime


class BudgetCategoryResponse(BaseModel):
    id: int
    name: str
    percentage: float
    allocated: float
    spent: float


class BudgetMonthListItem(BaseModel):
    id: int
    label: str
    salary: float
    currency: str
    is_current: bool
    total_spent: float = 0


class SalaryStateResponse(BaseModel):
    month: BudgetMonthListItem
    categories: List[BudgetCategoryResponse]
    expenses: List[ExpenseResponse]


class UpdateCategoryRequest(BaseModel):
    id: Optional[int] = None
    name: Name
    percentage: float = Field(gt=0, le=100)


class CreateMonthRequest(BaseModel):
    label: Name


class UpdateMonthRequest(BaseModel):
    label: Name
    salary: float = Field(gt=0, le=1_000_000_000)
    currency: Currency
    categories: List[UpdateCategoryRequest]


class CreateExpenseRequest(BaseModel):
    amount: float = Field(gt=0, le=1_000_000_000)
    expense_date: Optional[date] = None


class UpdateExpenseRequest(BaseModel):
    category_id: int
    amount: float = Field(gt=0, le=1_000_000_000)
    expense_date: date
