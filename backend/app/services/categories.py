import re
import sqlite3
from itertools import groupby
from typing import List, Optional

import pandas as pd

from ..constants.bank import UNCATEGORIZED
from ..repositories.bank import get_bank_records
from ..repositories.categories import (
    delete_category,
    fetch_categories,
    fetch_category_id,
    fetch_category_words,
    fetch_ignored_phrases,
    insert_category,
    replace_ignored_phrases,
    save_category_word,
    update_category,
)
from ..schemas.categories import (
    CategoriesResponse,
    Category,
    CategoryRequest,
    CategoryWordRequest,
    IgnoredPhrases,
    WordMatches,
)


class CategoryError(ValueError):
    pass


def word_pattern(word: str) -> str:
    text = word.strip('"')
    pattern = rf"(?<!\w){re.escape(text)}"
    return rf"{pattern}(?!\w)" if word == f'"{text}"' else pattern


def categorize_transactions(transactions) -> pd.DataFrame:
    transactions = pd.DataFrame(transactions)

    transactions["category"] = UNCATEGORIZED
    transactions["subcategory"] = ""

    for (_, category, subcategory), rows in groupby(
        fetch_category_words(), key=lambda row: row[:3]
    ):
        mask = transactions["description"].str.contains(
            "|".join(word_pattern(word) for *_, word in rows), case=False, na=False
        )
        transactions.loc[mask, ["category", "subcategory"]] = [category, subcategory]

    return transactions


def get_categories() -> CategoriesResponse:
    records, _ = get_bank_records(page=None)
    counts = {}
    if records:
        counts = (
            categorize_transactions(records)
            .groupby(["category", "subcategory"])
            .size()
            .to_dict()
        )

    return CategoriesResponse(
        categories=[
            Category(
                **category,
                transactions=counts.get(
                    (category["category"], category["subcategory"]), 0
                ),
            )
            for category in fetch_categories()
        ],
        uncategorized=counts.get((UNCATEGORIZED, ""), 0),
    )


def unique_words(words: List[str]) -> List[str]:
    return list({word.casefold(): word for word in words}.values())


def match_category_name(name: str) -> str:
    if name.casefold() == UNCATEGORIZED.casefold():
        raise CategoryError(
            f"{UNCATEGORIZED} is kept for transactions without a category"
        )

    return next(
        (
            existing["category"]
            for existing in fetch_categories()
            if existing["category"].casefold() == name.casefold()
        ),
        name,
    )


def create_category(payload: CategoryRequest) -> CategoriesResponse:
    try:
        insert_category(
            match_category_name(payload.category),
            payload.subcategory,
            unique_words(payload.words),
        )
    except sqlite3.IntegrityError:
        raise CategoryError(
            f"{payload.category} / {payload.subcategory} already exists"
        )
    return get_categories()


def edit_category(
    category_id: int, payload: CategoryRequest
) -> Optional[CategoriesResponse]:
    current = next((c for c in fetch_categories() if c["id"] == category_id), None)
    if current is None:
        return None

    words = unique_words(payload.words)
    kept = {word.casefold() for word in words}
    stored = {word.casefold() for word in current["words"]}

    try:
        update_category(
            category_id,
            match_category_name(payload.category),
            payload.subcategory,
            added=[word for word in words if word.casefold() not in stored],
            removed=[word for word in current["words"] if word.casefold() not in kept],
        )
    except sqlite3.IntegrityError:
        raise CategoryError(
            f"{payload.category} / {payload.subcategory} already exists"
        )
    return get_categories()


def remove_category(category_id: int) -> Optional[CategoriesResponse]:
    return get_categories() if delete_category(category_id) else None


def assign_word(payload: CategoryWordRequest) -> CategoriesResponse:
    category = match_category_name(payload.category)
    category_id = fetch_category_id(category, payload.subcategory)

    if category_id is None:
        insert_category(category, payload.subcategory, [payload.word])
    else:
        save_category_word(category_id, payload.word)
    return get_categories()


def count_word_matches(word: str) -> WordMatches:
    records, _ = get_bank_records(page=None)
    pattern = re.compile(word_pattern(word), re.IGNORECASE)
    return WordMatches(
        transactions=sum(bool(pattern.search(r["description"] or "")) for r in records)
    )


def get_ignored_phrases() -> IgnoredPhrases:
    return IgnoredPhrases(phrases=fetch_ignored_phrases())


def save_ignored_phrases(payload: IgnoredPhrases) -> IgnoredPhrases:
    replace_ignored_phrases(unique_words(payload.phrases))
    return get_ignored_phrases()
