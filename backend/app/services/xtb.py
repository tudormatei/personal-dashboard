from collections import defaultdict
from dataclasses import replace
from datetime import datetime, timedelta
import re
from typing import Any, Dict, List

import pandas as pd

from ..constants.config import TIMEZONE
from ..constants.investments import (
    DATE_FMT,
    SHARE_DECIMALS,
    XTB_CASH_FLOW_TYPE,
    XTB_TAX_TYPE,
)
from ..models.xtb import XtbOperation
from ..repositories.xtb import get_xtb_operations
from ..schemas.coverage import ImportCoverage
from .investments import compute_time_weighted_return, summarize_portfolio
from .prices import PriceServiceError, get_daily_prices


class InvalidXtbExportError(ValueError):
    pass


class NoXtbDataError(LookupError):
    pass


def get_xtb_coverage() -> List[ImportCoverage]:
    operations = get_xtb_operations()
    if not operations:
        return []

    return [
        ImportCoverage(
            source="XTB",
            records=len(operations),
            first_date=operations[0].date,
            last_date=operations[-1].date,
        )
    ]


def compute_open_lots(operations: List[XtbOperation]) -> Dict[str, List[dict]]:
    lots_by_symbol = defaultdict(list)

    for operation in operations:
        lots = lots_by_symbol[operation.symbol]

        if operation.quantity > 0:
            lots.append({"quantity": operation.quantity, "cost": -operation.amount})
            continue

        to_sell = -operation.quantity
        while to_sell > 0:
            if not lots:
                raise InvalidXtbExportError(
                    f"The purchase of {operation.symbol} sold on {operation.date} "
                    "is missing, export the full period from XTB"
                )

            sold = min(to_sell, lots[0]["quantity"])
            lots[0]["cost"] *= 1 - sold / lots[0]["quantity"]
            lots[0]["quantity"] = round(lots[0]["quantity"] - sold, SHARE_DECIMALS)
            to_sell = round(to_sell - sold, SHARE_DECIMALS)
            if lots[0]["quantity"] == 0:
                lots.pop(0)

    return {symbol: lots for symbol, lots in lots_by_symbol.items() if lots}


def running_total(
    operations: List[XtbOperation], field: str, dates: pd.DatetimeIndex
) -> pd.Series:
    amounts = pd.Series(
        [getattr(o, field) for o in operations],
        index=pd.to_datetime([o.date for o in operations]),
        dtype=float,
    )
    totals = amounts.groupby(level=0).sum().cumsum()

    return totals.reindex(dates, method="ffill").fillna(0).round(SHARE_DECIMALS)


async def request_xtb_period(start_date: str | None, end_date: str | None):
    if not start_date and not end_date:
        return None

    operations = get_xtb_operations()
    if not operations:
        raise NoXtbDataError("No XTB report imported yet, add one on the Upload page")

    today = datetime.now(TIMEZONE).strftime(DATE_FMT)
    start = max(start_date, operations[0].date)
    end = min(end_date, today)
    if start > end:
        return None

    operations = [o for o in operations if o.date <= end]
    opening = pd.Timestamp(start) - timedelta(days=1)
    dates = pd.bdate_range(start, end).union([opening, pd.Timestamp(end)])

    quantities = {
        symbol: running_total(
            [o for o in operations if o.symbol == symbol], "quantity", dates
        )
        for symbol in sorted({o.symbol for o in operations if o.quantity})
    }
    quantities = {s: q for s, q in quantities.items() if q.any()}
    prices = await get_daily_prices(list(quantities), operations[0].currency, dates)

    return build_xtb_report(operations, start, end, dates, quantities, prices)


def build_xtb_report(
    operations: List[XtbOperation],
    start: str,
    end: str,
    dates: pd.DatetimeIndex,
    quantities: Dict[str, pd.Series],
    prices: Dict[str, pd.Series],
) -> Dict[str, Any]:
    value_over_time = build_value_over_time(operations, dates, quantities, prices)
    in_period = merge_split_operations([o for o in operations if o.date >= start])
    statement_funds = build_statement_funds(in_period)
    flows = [
        f["amount"] for f in statement_funds if f["activityCode"] in ("DEP", "WITH")
    ]

    report = {
        "reports": 1,
        "fromDate": start,
        "toDate": end,
        "account": {
            "currency": operations[0].currency,
            "type": "XTB",
            "id": ", ".join(sorted({o.account for o in operations})),
        },
        "cashReport": {
            "starting": value_over_time[0]["cash"],
            "ending": value_over_time[-1]["cash"],
            "deposits": sum(f for f in flows if f > 0),
            "withdrawals": -sum(f for f in flows if f < 0),
        },
        "valueOverTime": value_over_time,
        "statementFunds": statement_funds,
        "openPositions": build_open_positions(
            operations, prices, value_over_time[-1]["total"]
        ),
        "trades": [
            {
                "date": o.date,
                "quantity": o.quantity,
                "tradePrice": o.price,
                "ibCommission": None,
                "buySell": "BUY" if o.quantity > 0 else "SELL",
                "netCash": o.amount,
                "symbol": o.symbol,
            }
            for o in in_period
            if o.quantity
        ],
        "cashTransactions": [
            {"date": o.date, "amount": o.amount, "type": o.type, "fxRateToBase": None}
            for o in in_period
            if not o.quantity
        ],
        "timeWeightedReturn": compute_time_weighted_return(
            value_over_time, statement_funds
        ),
    }

    return {**report, "summary": summarize_portfolio(report)}


def build_value_over_time(
    operations: List[XtbOperation],
    dates: pd.DatetimeIndex,
    quantities: Dict[str, pd.Series],
    prices: Dict[str, pd.Series],
) -> List[Dict[str, Any]]:
    cash = running_total(operations, "amount", dates)
    total = cash.copy()

    for symbol, quantity in quantities.items():
        held = quantity > 0
        if prices[symbol][held].isna().any():
            raise PriceServiceError(f"No prices found for {symbol}")
        total[held] += quantity[held] * prices[symbol][held]

    return [
        {
            "date": day.strftime(DATE_FMT),
            "cash": round(cash[day], 2),
            "total": round(total[day], 2),
        }
        for day in dates
    ]


def build_statement_funds(operations: List[XtbOperation]) -> List[Dict[str, Any]]:
    return [
        {
            "amount": o.amount,
            "symbol": o.symbol,
            "date": o.date,
            "activityCode": get_activity_code(o),
            "activityDescription": get_activity_description(o),
        }
        for o in operations
    ]


def get_activity_code(operation: XtbOperation) -> str:
    if operation.quantity:
        return "BUY" if operation.quantity > 0 else "SELL"
    if re.search(XTB_CASH_FLOW_TYPE, operation.type, re.IGNORECASE):
        return "DEP" if operation.amount > 0 else "WITH"
    return "OTHER"


def get_activity_description(operation: XtbOperation) -> str:
    if operation.quantity:
        side = "Buy" if operation.quantity > 0 else "Sell"
        return f"{side} {operation.symbol}"
    return f"{operation.type} {operation.symbol}".strip()


def merge_split_operations(operations: List[XtbOperation]) -> List[XtbOperation]:
    merged = {}

    for o in operations:
        key = (o.account, o.date, o.symbol, o.type, o.price)
        if not o.quantity and not re.search(XTB_TAX_TYPE, o.type, re.IGNORECASE):
            key = (o.account, o.id)

        total = merged.get(key)
        merged[key] = (
            replace(
                total,
                quantity=round(total.quantity + o.quantity, SHARE_DECIMALS),
                amount=round(total.amount + o.amount, 2),
            )
            if total
            else o
        )

    return list(merged.values())


def build_open_positions(
    operations: List[XtbOperation], prices: Dict[str, pd.Series], total_value: float
) -> List[Dict[str, Any]]:
    instruments = {o.symbol: o.instrument for o in operations}
    positions = []

    for symbol, lots in compute_open_lots(operations).items():
        quantity = round(sum(lot["quantity"] for lot in lots), SHARE_DECIMALS)
        cost = sum(lot["cost"] for lot in lots)
        price = prices[symbol].iloc[-1]
        positions.append(
            {
                "currency": operations[0].currency,
                "symbol": symbol,
                "description": instruments[symbol],
                "position": quantity,
                "markPrice": price,
                "positionValue": round(quantity * price, 2),
                "costBasisPrice": cost / quantity,
                "costBasisMoney": round(cost, 2),
                "percentOfNAV": round(quantity * price / total_value * 100, 2),
                "fxRateToBase": 1,
            }
        )

    return sorted(positions, key=lambda p: p["positionValue"], reverse=True)
