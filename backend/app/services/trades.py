from datetime import datetime, timedelta
import re
from typing import Any, Dict, List

from ..constants.investments import (
    FLEX_CANCELLED_SUFFIX,
    FLEX_CANCELLED_TRADE_CODE,
    FLEX_CONVERSION_SYMBOL,
    FLEX_DATETIME_FMT,
    MAX_FILL_GAP_SECONDS,
    MAX_FILL_PRICE_GAP,
    SHARE_DECIMALS,
)
from ..utils.formatting import yyyymmdd_to_iso


def build_trades(flex_trades: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    trades = [
        {
            "time": datetime.strptime(t["@dateTime"], FLEX_DATETIME_FMT),
            "date": yyyymmdd_to_iso(t["@tradeDate"]),
            "quantity": t["@quantity"],
            "tradePrice": t["@tradePrice"],
            "ibCommission": t["@ibCommission"],
            "buySell": t["@buySell"],
            "netCash": t["@netCash"],
            "symbol": t["@symbol"],
        }
        for t in flex_trades
        if not re.fullmatch(FLEX_CONVERSION_SYMBOL, t["@symbol"])
    ]
    merged = merge_fills(remove_cancelled_trades(trades))

    return [{k: v for k, v in trade.items() if k != "time"} for trade in merged]


def remove_cancelled_trades(trades: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    kept = [t for t in trades if not t["buySell"].endswith(FLEX_CANCELLED_SUFFIX)]

    for cancelled in trades:
        if not cancelled["buySell"].endswith(FLEX_CANCELLED_SUFFIX):
            continue

        originals = [
            t
            for t in kept
            if t["symbol"] == cancelled["symbol"]
            and t["quantity"] == -cancelled["quantity"]
            and t["tradePrice"] == cancelled["tradePrice"]
        ]
        if not originals:
            kept.append(cancelled)
            continue

        kept.remove(
            min(originals, key=lambda t: abs(t["netCash"] + cancelled["netCash"]))
        )

    return kept


def remove_cancelled_funds(funds: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    kept = [f for f in funds if f["activityCode"] != FLEX_CANCELLED_TRADE_CODE]

    for cancelled in funds:
        if cancelled["activityCode"] != FLEX_CANCELLED_TRADE_CODE:
            continue

        original = next(
            (
                f
                for f in kept
                if f["symbol"] == cancelled["symbol"]
                and f["amount"] == -cancelled["amount"]
            ),
            None,
        )
        if original:
            kept.remove(original)
        else:
            kept.append(cancelled)

    return kept


def is_same_order(fill: Dict[str, Any], order: Dict[str, Any]) -> bool:
    price_gap = abs(fill["tradePrice"] - order["tradePrice"]) / order["tradePrice"]

    return (
        fill["symbol"] == order["symbol"]
        and fill["buySell"] == order["buySell"]
        and fill["time"] - order["time"] <= timedelta(seconds=MAX_FILL_GAP_SECONDS)
        and price_gap <= MAX_FILL_PRICE_GAP
    )


def merge_fills(trades: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    orders = []

    for fill in sorted(trades, key=lambda t: t["time"]):
        order = next((o for o in orders if is_same_order(fill, o)), None)
        if order is None:
            orders.append({**fill})
            continue

        quantity = order["quantity"] + fill["quantity"]
        cost = (
            order["tradePrice"] * order["quantity"]
            + fill["tradePrice"] * fill["quantity"]
        )
        order["tradePrice"] = round(cost / quantity, SHARE_DECIMALS)
        order["quantity"] = round(quantity, SHARE_DECIMALS)
        order["ibCommission"] = round(order["ibCommission"] + fill["ibCommission"], 2)
        order["netCash"] = round(order["netCash"] + fill["netCash"], 2)

    return orders
