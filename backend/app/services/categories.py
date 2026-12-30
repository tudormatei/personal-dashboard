import re
import sqlite3
import unicodedata
from typing import List, Optional, Set

import pandas as pd

from ..constants.bank import (
    COUNTRY_AND_CITY,
    EXCHANGE_TYPE,
    INGRO_CARD_PAYMENT,
    MAX_WORD_EXAMPLES,
    OWN_TRANSFERS,
    REFERENCE_CODE,
    TRAILING_MONTH,
    TRANSFER_PREFIX,
    TRANSFER_TYPES,
    TRANSFERS,
    UNCATEGORIZED,
)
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
    MatchedTransaction,
    UncategorizedGroup,
    UncategorizedResponse,
    UncategorizedTransaction,
    WordMatches,
)


class CategoryError(ValueError):
    pass


def without_accents(text: str) -> str:
    if text.isascii():
        return text

    letters = unicodedata.normalize("NFKD", text)
    return "".join(letter for letter in letters if not unicodedata.combining(letter))


def word_pattern(word: str) -> str:
    word = without_accents(word)
    text = word.strip('"')
    pattern = rf"(?<!\w){re.escape(text)}"
    return rf"{pattern}(?!\w)" if word == f'"{text}"' else pattern


def is_transfer(transaction_type: Optional[str]) -> bool:
    return (transaction_type or "").lower().startswith(TRANSFER_TYPES)


def is_automatic(category: dict) -> bool:
    return (category["category"], category["subcategory"]) == TRANSFERS


def own_transfer_patterns() -> List[List[re.Pattern]]:
    return [
        [
            re.compile(rf"\b{re.escape(word)}(?:\W|$)", re.IGNORECASE)
            for word in without_accents(phrase).split()
        ]
        for phrase in fetch_ignored_phrases()
    ]


def is_own_transfer(
    description: str, transaction_type: Optional[str], phrases: List[List[re.Pattern]]
) -> bool:
    return (transaction_type or "").lower() == EXCHANGE_TYPE or any(
        all(word.search(description) for word in phrase) for phrase in phrases
    )


def find_category(
    description: Optional[str],
    transaction_type: Optional[str],
    words: List[tuple],
    own_transfers: List[List[re.Pattern]],
) -> tuple[str, str]:
    description = without_accents(description or "")
    if is_own_transfer(description, transaction_type, own_transfers):
        return OWN_TRANSFERS, ""

    text = description.lower()

    for _, category, subcategory, word in words:
        if word.strip('"').lower() in text and re.search(
            word_pattern(word), description, re.IGNORECASE
        ):
            return category, subcategory

    return TRANSFERS if is_transfer(transaction_type) else (UNCATEGORIZED, "")


def categorize_transactions(transactions) -> pd.DataFrame:
    transactions = pd.DataFrame(transactions)
    latest_words_first = [
        (*category, without_accents(word))
        for *category, word in reversed(fetch_category_words())
    ]

    own_transfers = own_transfer_patterns()

    transactions[["category", "subcategory"]] = [
        find_category(description, transaction_type, latest_words_first, own_transfers)
        for description, transaction_type in zip(
            transactions["description"], transactions["type"]
        )
    ]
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
                automatic=is_automatic(category),
            )
            for category in fetch_categories()
        ],
        uncategorized=counts.get((UNCATEGORIZED, ""), 0),
        own_transfers=counts.get((OWN_TRANSFERS, ""), 0),
    )


def unique_words(words: List[str]) -> List[str]:
    return list({word.casefold(): word for word in words}.values())


def match_category_name(name: str) -> str:
    if name.casefold() == UNCATEGORIZED.casefold():
        raise CategoryError(
            f"{UNCATEGORIZED} is kept for transactions without a category"
        )
    if name.casefold() == OWN_TRANSFERS.casefold():
        raise CategoryError(
            f"{OWN_TRANSFERS} is kept for transfers between your accounts"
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

    if is_automatic(current) and not is_automatic(payload.model_dump()):
        raise CategoryError(f"{' / '.join(TRANSFERS)} can't be renamed")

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
    if any(is_automatic(c) for c in fetch_categories() if c["id"] == category_id):
        raise CategoryError(f"{' / '.join(TRANSFERS)} can't be deleted")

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
    records, _ = get_bank_records(order="desc", page=None)
    pattern = re.compile(word_pattern(word), re.IGNORECASE)
    matches = [
        r for r in records if pattern.search(without_accents(r["description"] or ""))
    ]
    if not matches:
        return WordMatches(transactions=0, categorized=0, examples=[])

    df = categorize_transactions(matches)
    df["categorized"] = df["category"] != UNCATEGORIZED
    examples = df.sort_values("categorized", ascending=False, kind="stable")

    return WordMatches(
        transactions=len(df),
        categorized=int(df["categorized"].sum()),
        examples=[
            MatchedTransaction(**transaction)
            for transaction in examples.head(MAX_WORD_EXAMPLES).to_dict(
                orient="records"
            )
        ],
    )


def suggest_word(description: Optional[str]) -> str:
    description = description or ""
    payee = re.sub(
        TRANSFER_PREFIX, "", description.split(" | ")[0], flags=re.IGNORECASE
    )
    if INGRO_CARD_PAYMENT in description:
        payee = re.sub(COUNTRY_AND_CITY, "", payee)

    name = re.split(REFERENCE_CODE, payee, maxsplit=1)[0]
    name = re.sub(TRAILING_MONTH, "", name, flags=re.IGNORECASE)
    return name[:100].strip(" -")


def shortest_match(word: str, words: Set[str]) -> str:
    parts = word.split(" ")
    prefixes = (" ".join(parts[:end]) for end in range(1, len(parts)))
    return next((prefix for prefix in prefixes if prefix in words), word)


def get_uncategorized() -> UncategorizedResponse:
    records, _ = get_bank_records(order="desc", page=None)
    if not records:
        return UncategorizedResponse(groups=[])

    df = categorize_transactions(records)
    df = df[df["category"] == UNCATEGORIZED].copy()
    df["word"] = df["description"].map(suggest_word)
    df["key"] = df["word"].str.casefold()
    words = set(df["key"])
    df["key"] = [shortest_match(key, words) for key in df["key"]]

    groups = []
    for key, rows in df.groupby("key", sort=False):
        transactions = rows.to_dict(orient="records")
        word = next(t["word"] for t in transactions if t["word"].casefold() == key)
        groups.append(
            UncategorizedGroup(
                word=word,
                transactions=[UncategorizedTransaction(**t) for t in transactions],
            )
        )

    return UncategorizedResponse(
        groups=sorted(groups, key=lambda group: -len(group.transactions))
    )


def get_ignored_phrases() -> IgnoredPhrases:
    return IgnoredPhrases(phrases=fetch_ignored_phrases())


def save_ignored_phrases(payload: IgnoredPhrases) -> IgnoredPhrases:
    replace_ignored_phrases(unique_words(payload.phrases))
    return get_ignored_phrases()
