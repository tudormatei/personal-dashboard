import sqlite3
from dataclasses import astuple
from typing import List

from ..constants.config import DB_PATH
from ..models.xtb import XtbOperation


def init_xtb_table():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS xtb_operations (
            account TEXT NOT NULL,
            id INTEGER NOT NULL,
            currency TEXT NOT NULL,
            time TEXT NOT NULL,
            type TEXT NOT NULL,
            symbol TEXT NOT NULL,
            instrument TEXT NOT NULL,
            amount REAL NOT NULL,
            quantity REAL NOT NULL,
            price REAL NOT NULL,
            PRIMARY KEY (account, id)
        )
        """
    )
    conn.commit()
    conn.close()


def insert_xtb_operations(operations: List[XtbOperation]) -> int:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR IGNORE INTO xtb_operations
        (account, id, currency, time, type, symbol, instrument, amount, quantity, price)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [astuple(operation) for operation in operations],
    )
    inserted_count = cur.rowcount
    conn.commit()
    conn.close()

    return inserted_count


def get_xtb_operations() -> List[XtbOperation]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT account, id, currency, time, type, symbol, instrument, amount, quantity, price
        FROM xtb_operations
        ORDER BY time, id
        """
    )
    operations = [XtbOperation(*row) for row in cur.fetchall()]
    conn.close()

    return operations
