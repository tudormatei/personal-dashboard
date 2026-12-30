from datetime import datetime
from typing import Optional

from ..constants.config import DB_PATH
import sqlite3


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def init_salary_tables():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS budget_months (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT NOT NULL,
            salary REAL NOT NULL,
            currency TEXT NOT NULL,
            is_current INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        )
        """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS budget_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            month_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            percentage REAL NOT NULL,
            allocated REAL NOT NULL,
            spent REAL NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,

            FOREIGN KEY (month_id)
            REFERENCES budget_months(id)
            ON DELETE CASCADE
        )
        """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS budget_expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            created_at TEXT NOT NULL,

            FOREIGN KEY (category_id)
            REFERENCES budget_categories(id)
            ON DELETE CASCADE
        )
        """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS budget_category_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            old_percentage REAL,
            new_percentage REAL,
            changed_at TEXT NOT NULL,

            FOREIGN KEY (category_id)
            REFERENCES budget_categories(id)
            ON DELETE CASCADE
        )
        """)

    conn.commit()
    conn.close()


def insert_categories(
    cursor: sqlite3.Cursor,
    month_id: int,
    categories: list[dict],
) -> None:
    now = datetime.now().isoformat()

    cursor.executemany(
        """
        INSERT INTO budget_categories (
            month_id,
            name,
            percentage,
            allocated,
            spent,
            created_at
        )
        VALUES (?, ?, ?, ?, 0, ?)
        """,
        [
            (month_id, c["name"], c["percentage"], c["allocated"], now)
            for c in categories
        ],
    )


def start_month(
    label: str,
    salary: float,
    currency: str,
    categories: list[dict],
) -> int:
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE budget_months SET is_current = 0 WHERE is_current = 1
            """)

        cursor.execute(
            """
            INSERT INTO budget_months (
                label,
                salary,
                currency,
                is_current,
                created_at
            )
            VALUES (?, ?, ?, 1, ?)
            """,
            (label, salary, currency, datetime.now().isoformat()),
        )

        month_id = cursor.lastrowid

        insert_categories(cursor, month_id, categories)

        connection.commit()

        return month_id


def update_month(
    month_id: int,
    label: str,
    salary: float,
    currency: str,
    categories: list[dict],
) -> None:
    kept = [c for c in categories if c["id"] is not None]
    added = [c for c in categories if c["id"] is None]

    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE budget_months
            SET
                label = ?,
                salary = ?,
                currency = ?
            WHERE id = ?
            """,
            (label, salary, currency, month_id),
        )

        placeholders = ", ".join("?" for _ in kept)
        cursor.execute(
            f"""
            DELETE FROM budget_categories
            WHERE month_id = ? AND id NOT IN ({placeholders})
            """,
            (month_id, *(c["id"] for c in kept)),
        )

        cursor.executemany(
            """
            UPDATE budget_categories
            SET
                name = ?,
                percentage = ?,
                allocated = ?
            WHERE id = ? AND month_id = ?
            """,
            [
                (c["name"], c["percentage"], c["allocated"], c["id"], month_id)
                for c in kept
            ],
        )

        insert_categories(cursor, month_id, added)

        connection.commit()


def fetch_latest_month(with_categories: bool = False) -> Optional[dict]:
    condition = (
        "WHERE id IN (SELECT month_id FROM budget_categories)"
        if with_categories
        else ""
    )

    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute(f"""
            SELECT *
            FROM budget_months
            {condition}
            ORDER BY is_current DESC, created_at DESC
            LIMIT 1
            """)

        row = cursor.fetchone()

        return dict(row) if row else None


def fetch_current_month() -> Optional[dict]:
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM budget_months
            WHERE is_current = 1
            LIMIT 1
            """)

        row = cursor.fetchone()

        return dict(row) if row else None


def fetch_month_by_id(month_id: int) -> Optional[dict]:
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT *
            FROM budget_months
            WHERE id = ?
            LIMIT 1
            """,
            (month_id,),
        )

        row = cursor.fetchone()

        return dict(row) if row else None


def fetch_month_history() -> list[dict]:
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                m.*,
                COALESCE(SUM(c.spent), 0) as total_spent
            FROM budget_months m
            LEFT JOIN budget_categories c ON c.month_id = m.id
            GROUP BY m.id
            ORDER BY m.is_current DESC, m.created_at DESC
            """)

        rows = cursor.fetchall()

        return [dict(row) for row in rows]


def fetch_categories(month_id: int) -> list[dict]:
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT *
            FROM budget_categories
            WHERE month_id = ?
            ORDER BY id
            """,
            (month_id,),
        )

        rows = cursor.fetchall()

        return [dict(row) for row in rows]


def refresh_spent(cursor: sqlite3.Cursor, category_id: int) -> None:
    cursor.execute(
        """
        UPDATE budget_categories
        SET spent = (
            SELECT COALESCE(SUM(amount), 0)
            FROM budget_expenses
            WHERE category_id = budget_categories.id
        )
        WHERE id = ?
        """,
        (category_id,),
    )


def create_expense(
    category_id: int,
    amount: float,
    created_at: str,
) -> int:
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO budget_expenses (
                category_id,
                amount,
                created_at
            )
            VALUES (?, ?, ?)
            """,
            (category_id, amount, created_at),
        )

        expense_id = cursor.lastrowid

        refresh_spent(cursor, category_id)

        connection.commit()

        return expense_id


def update_expense(
    expense_id: int,
    category_id: int,
    amount: float,
    created_at: str,
) -> None:
    with get_connection() as connection:
        cursor = connection.cursor()

        previous = cursor.execute(
            "SELECT category_id FROM budget_expenses WHERE id = ?", (expense_id,)
        ).fetchone()

        cursor.execute(
            """
            UPDATE budget_expenses
            SET
                category_id = ?,
                amount = ?,
                created_at = ?
            WHERE id = ?
            """,
            (category_id, amount, created_at, expense_id),
        )

        for changed_id in {previous["category_id"], category_id}:
            refresh_spent(cursor, changed_id)

        connection.commit()


def delete_expense(expense_id: int, category_id: int) -> None:
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute("DELETE FROM budget_expenses WHERE id = ?", (expense_id,))

        refresh_spent(cursor, category_id)

        connection.commit()


def fetch_category(category_id: int) -> Optional[dict]:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT id, month_id FROM budget_categories WHERE id = ?",
            (category_id,),
        ).fetchone()

        return dict(row) if row else None


def fetch_expense(expense_id: int) -> Optional[dict]:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT
                e.id,
                e.amount,
                e.created_at as date,
                c.id as categoryId,
                c.name as categoryName,
                c.month_id
            FROM budget_expenses e
            JOIN budget_categories c
                ON e.category_id = c.id
            WHERE e.id = ?
            """,
            (expense_id,),
        ).fetchone()

        return dict(row) if row else None


def fetch_expenses(month_id: int) -> list[dict]:
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                e.id,
                e.amount,
                e.created_at as date,
                c.id as categoryId,
                c.name as categoryName
            FROM budget_expenses e
            JOIN budget_categories c
                ON e.category_id = c.id
            WHERE c.month_id = ?
            ORDER BY e.created_at DESC
            """,
            (month_id,),
        )

        rows = cursor.fetchall()

        return [dict(row) for row in rows]


def delete_month(month_id: int) -> bool:
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute(
            """
            DELETE FROM budget_months
            WHERE id = ?
            """,
            (month_id,),
        )
        deleted = cursor.rowcount > 0

        cursor.execute("""
            UPDATE budget_months
            SET is_current = 1
            WHERE id = (
                SELECT id FROM budget_months ORDER BY created_at DESC LIMIT 1
            )
            AND NOT EXISTS (SELECT 1 FROM budget_months WHERE is_current = 1)
            """)

        connection.commit()

        return deleted
