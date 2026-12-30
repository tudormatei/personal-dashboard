import re
from typing import Any, BinaryIO, Dict, List
import zipfile

import pandas as pd

from ..constants.config import TIMEZONE
from ..constants.investments import (
    XTB_CASH_COLUMNS,
    XTB_CASH_SHEET,
    XTB_POSITIONS_SHEET,
    XTB_SHEETS,
    XTB_TRADE_COMMENT,
    XTB_TRADE_TYPE,
)
from ..models.xtb import XtbOperation
from ..repositories.xtb import get_xtb_operations, insert_xtb_operations
from .xtb import InvalidXtbExportError, compute_open_lots


def is_xtb_workbook(file: BinaryIO) -> bool:
    try:
        with pd.ExcelFile(file, engine="openpyxl") as workbook:
            return XTB_SHEETS <= set(workbook.sheet_names)
    except (zipfile.BadZipFile, KeyError, ValueError):
        return False


def process_xtb_file(file: BinaryIO) -> Dict[str, int]:
    try:
        operations = read_xtb_export(file)
    except InvalidXtbExportError:
        raise
    except (zipfile.BadZipFile, KeyError, ValueError):
        raise InvalidXtbExportError("The file is damaged or not an XTB report")

    if not operations:
        raise InvalidXtbExportError("The report has no cash operations")

    stored = get_xtb_operations()
    if len({o.currency for o in [*stored, *operations]}) > 1:
        raise InvalidXtbExportError(
            "XTB accounts in different currencies are not supported"
        )

    merged = {(o.account, o.id): o for o in [*operations, *stored]}
    compute_open_lots(sorted(merged.values(), key=lambda o: (o.time, o.id)))

    inserted = insert_xtb_operations(operations)

    return {"imported": inserted, "duplicates": len(operations) - inserted}


def read_xtb_export(file: BinaryIO) -> List[XtbOperation]:
    with zipfile.ZipFile(file) as archive:
        names = archive.namelist()
        if "xl/workbook.xml" in names:
            file.seek(0)
            return read_xtb_workbook(file)

        reports = [name for name in names if name.lower().endswith(".xlsx")]
        if not reports:
            raise InvalidXtbExportError("The zip file has no XTB report")

        operations = []
        for report in reports:
            with archive.open(report) as workbook:
                operations.extend(read_xtb_workbook(workbook))

        return operations


def read_xtb_workbook(workbook: BinaryIO) -> List[XtbOperation]:
    sheets = pd.read_excel(workbook, sheet_name=None, header=None, engine="openpyxl")
    if not XTB_SHEETS <= sheets.keys():
        raise InvalidXtbExportError("The file is not an XTB account report in English")

    cash_sheet = sheets[XTB_CASH_SHEET]
    account = str(cash_sheet.iat[0, 1])
    currency = read_table(sheets[XTB_POSITIONS_SHEET], {"Metric", "Currency"})[
        "Currency"
    ].iloc[0]
    rows = read_table(cash_sheet, XTB_CASH_COLUMNS)

    return [
        parse_operation(account, currency, row)
        for row in rows[rows["ID"].notna()].to_dict("records")
    ]


def read_table(sheet: pd.DataFrame, columns: set[str]) -> pd.DataFrame:
    for position, row in enumerate(sheet.itertuples(index=False)):
        if columns <= set(row):
            table = sheet.iloc[position + 1 :].set_axis(list(row), axis=1)
            if table.empty:
                break
            return table

    raise InvalidXtbExportError(
        f"The report is missing data: {', '.join(sorted(columns))}"
    )


def parse_operation(
    account: str, currency: str, row: Dict[str, Any]
) -> XtbOperation:
    operation_type = str(row["Type"])
    comment = "" if pd.isna(row["Comment"]) else str(row["Comment"]).strip()
    trade = re.fullmatch(XTB_TRADE_COMMENT, comment)
    is_trade = re.search(XTB_TRADE_TYPE, operation_type, re.IGNORECASE)

    if bool(trade) != bool(is_trade):
        raise InvalidXtbExportError(
            f"Could not read operation {row['ID']} ({operation_type})"
        )

    quantity, price = 0.0, 0.0
    if trade:
        side, shares, price = trade.groups()
        quantity = float(shares) if side == "OPEN" else -float(shares)

    time = pd.Timestamp(row["Time"]).tz_localize("UTC").tz_convert(TIMEZONE)

    return XtbOperation(
        account=account,
        id=int(row["ID"]),
        currency=currency,
        time=time.strftime("%Y-%m-%dT%H:%M:%S"),
        type=operation_type,
        symbol="" if pd.isna(row["Ticker"]) else row["Ticker"],
        instrument="" if pd.isna(row["Instrument"]) else row["Instrument"],
        amount=float(row["Amount"]),
        quantity=quantity,
        price=float(price),
    )
