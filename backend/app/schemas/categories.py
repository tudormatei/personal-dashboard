from datetime import datetime
from typing import Annotated, List

from pydantic import BaseModel, Field, StringConstraints

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)
]
Word = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=100, pattern=r"\w.*\w"),
]
Words = Annotated[List[Word], Field(max_length=500)]


class CategoryRequest(BaseModel):
    category: Name
    subcategory: Name
    words: Words = []


class CategoryWordRequest(BaseModel):
    category: Name
    subcategory: Name
    word: Word


class UncategorizedTransaction(BaseModel):
    id: int
    date: datetime
    description: str
    amount: float


class MatchedTransaction(UncategorizedTransaction):
    category: str
    subcategory: str


class WordMatches(BaseModel):
    transactions: int
    categorized: int
    examples: List[MatchedTransaction]


class UncategorizedGroup(BaseModel):
    word: str
    transactions: List[UncategorizedTransaction]


class UncategorizedResponse(BaseModel):
    groups: List[UncategorizedGroup]


class Category(BaseModel):
    id: int
    category: str
    subcategory: str
    words: List[str]
    transactions: int
    automatic: bool


class CategoriesResponse(BaseModel):
    categories: List[Category]
    uncategorized: int
    own_transfers: int


class IgnoredPhrases(BaseModel):
    phrases: Words
