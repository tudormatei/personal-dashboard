from contextlib import contextmanager
from typing import Optional

from fastapi import APIRouter, HTTPException, status

from ...schemas.categories import (
    CategoriesResponse,
    CategoryRequest,
    CategoryWordRequest,
    IgnoredPhrases,
    UncategorizedResponse,
    Word,
    WordMatches,
)
from ...services.categories import (
    CategoryError,
    assign_word,
    count_word_matches,
    create_category,
    edit_category,
    get_categories,
    get_ignored_phrases,
    get_uncategorized,
    remove_category,
    save_ignored_phrases,
)

router = APIRouter(prefix="/bank")


@contextmanager
def category_errors():
    try:
        yield
    except CategoryError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


def require_category(response: Optional[CategoriesResponse]) -> CategoriesResponse:
    if response is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )
    return response


@router.get("/categories")
def list_categories() -> CategoriesResponse:
    return get_categories()


@router.post("/categories", status_code=status.HTTP_201_CREATED)
def add_category(payload: CategoryRequest) -> CategoriesResponse:
    with category_errors():
        return create_category(payload)


@router.put("/categories/{category_id}")
def update_category(category_id: int, payload: CategoryRequest) -> CategoriesResponse:
    with category_errors():
        return require_category(edit_category(category_id, payload))


@router.delete("/categories/{category_id}")
def delete_category(category_id: int) -> CategoriesResponse:
    with category_errors():
        return require_category(remove_category(category_id))


@router.get("/uncategorized")
def list_uncategorized() -> UncategorizedResponse:
    return get_uncategorized()


@router.get("/category-words")
def get_word_matches(word: Word) -> WordMatches:
    return count_word_matches(word)


@router.put("/category-words")
def set_word_category(payload: CategoryWordRequest) -> CategoriesResponse:
    with category_errors():
        return assign_word(payload)


@router.get("/ignored-phrases")
def list_ignored_phrases() -> IgnoredPhrases:
    return get_ignored_phrases()


@router.put("/ignored-phrases")
def update_ignored_phrases(payload: IgnoredPhrases) -> IgnoredPhrases:
    return save_ignored_phrases(payload)
