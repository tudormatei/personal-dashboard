import sqlite3
from typing import List, Optional

from ..constants.bank import TRANSFERS
from ..constants.config import DB_PATH


def init_category_tables():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS bank_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL COLLATE NOCASE,
            subcategory TEXT NOT NULL COLLATE NOCASE,
            UNIQUE(category, subcategory)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS bank_category_words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            word TEXT NOT NULL COLLATE NOCASE UNIQUE,
            FOREIGN KEY (category_id) REFERENCES bank_categories(id) ON DELETE CASCADE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS bank_ignored_phrases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phrase TEXT NOT NULL COLLATE NOCASE UNIQUE
        )
        """
    )

    cur.execute(
        "INSERT OR IGNORE INTO bank_categories (category, subcategory) VALUES (?, ?)",
        TRANSFERS,
    )

    conn.commit()
    conn.close()


def fetch_categories() -> List[dict]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT id, category, subcategory
        FROM bank_categories
        ORDER BY category, subcategory
        """
    )
    categories = [
        {"id": r[0], "category": r[1], "subcategory": r[2], "words": []}
        for r in cur.fetchall()
    ]
    by_id = {category["id"]: category for category in categories}

    cur.execute("SELECT category_id, word FROM bank_category_words ORDER BY word")
    for category_id, word in cur.fetchall():
        by_id[category_id]["words"].append(word)

    conn.close()
    return categories


def fetch_category_words() -> List[tuple[int, str, str, str]]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT c.id, c.category, c.subcategory, w.word
        FROM bank_category_words w
        JOIN bank_categories c ON c.id = w.category_id
        ORDER BY w.id
        """
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def move_words(cur: sqlite3.Cursor, category_id: int, words: List[str]):
    cur.executemany(
        "DELETE FROM bank_category_words WHERE word = ?", [(word,) for word in words]
    )
    cur.executemany(
        "INSERT INTO bank_category_words (category_id, word) VALUES (?, ?)",
        [(category_id, word) for word in words],
    )


def insert_category(category: str, subcategory: str, words: List[str]) -> int:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO bank_categories (category, subcategory) VALUES (?, ?)",
            (category, subcategory),
        )
        category_id = cur.lastrowid
        move_words(cur, category_id, words)
        conn.commit()
        return category_id
    finally:
        conn.close()


def update_category(
    category_id: int,
    category: str,
    subcategory: str,
    added: List[str],
    removed: List[str],
) -> bool:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE bank_categories SET category = ?, subcategory = ? WHERE id = ?",
            (category, subcategory, category_id),
        )
        if cur.rowcount == 0:
            return False

        cur.executemany(
            "DELETE FROM bank_category_words WHERE category_id = ? AND word = ?",
            [(category_id, word) for word in removed],
        )
        move_words(cur, category_id, added)
        conn.commit()
        return True
    finally:
        conn.close()


def save_category_word(category_id: int, word: str):
    conn = sqlite3.connect(DB_PATH)
    move_words(conn.cursor(), category_id, [word])
    conn.commit()
    conn.close()


def delete_category(category_id: int) -> bool:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("DELETE FROM bank_category_words WHERE category_id = ?", (category_id,))
    cur.execute("DELETE FROM bank_categories WHERE id = ?", (category_id,))
    deleted = cur.rowcount > 0

    conn.commit()
    conn.close()
    return deleted


def fetch_category_id(category: str, subcategory: str) -> Optional[int]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT id FROM bank_categories WHERE category = ? AND subcategory = ?",
        (category, subcategory),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def fetch_ignored_phrases() -> List[str]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT phrase FROM bank_ignored_phrases ORDER BY phrase")
    phrases = [row[0] for row in cur.fetchall()]
    conn.close()
    return phrases


def replace_ignored_phrases(phrases: List[str]):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DELETE FROM bank_ignored_phrases")
    cur.executemany(
        "INSERT INTO bank_ignored_phrases (phrase) VALUES (?)",
        [(phrase,) for phrase in phrases],
    )
    conn.commit()
    conn.close()
