import asyncio
from collections import defaultdict
from typing import Any, Dict, List

import pandas as pd

from ..constants.investments import OVERVIEW_CURRENCY
from .investments import (
    compute_time_weighted_return,
    get_cash_flows,
    request_full_period,
    summarize_portfolio,
)
from .prices import get_exchange_rates
from .xtb import NoXtbDataError, request_xtb_period


async def request_imported_xtb_period(start_date: str | None, end_date: str | None):
    try:
        return await request_xtb_period(start_date, end_date)
    except NoXtbDataError:
        return None


async def get_investments_overview(start_date: str | None, end_date: str | None):
    ibkr, xtb = await asyncio.gather(
        request_full_period(start_date, end_date),
        request_imported_xtb_period(start_date, end_date),
    )
    reports = {
        broker: report for broker, report in (("ibkr", ibkr), ("xtb", xtb)) if report
    }
    if not reports:
        return None

    portfolios = await convert_reports(reports)

    return {
        "currency": OVERVIEW_CURRENCY,
        "fromDate": min(report["fromDate"] for report in reports.values()),
        "toDate": max(report["toDate"] for report in reports.values()),
        **build_overview(portfolios),
    }


async def convert_reports(
    reports: Dict[str, Dict[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    days = [
        item["date"]
        for report in reports.values()
        for item in [*report["valueOverTime"], *report["statementFunds"]]
    ]
    dates = pd.date_range(min(days), max(days))
    currencies = {report["account"]["currency"] for report in reports.values()}
    rates = await get_exchange_rates(
        sorted(currencies - {OVERVIEW_CURRENCY}), OVERVIEW_CURRENCY, dates
    )
    same_currency = pd.Series(1.0, index=dates)

    return {
        broker: convert_report(
            report, rates.get(report["account"]["currency"], same_currency)
        )
        for broker, report in reports.items()
    }


def convert_report(report: Dict[str, Any], rates: pd.Series) -> Dict[str, Any]:
    return build_portfolio(
        value_over_time=[
            {
                "date": point["date"],
                "cash": point["cash"] * rates[point["date"]],
                "total": point["total"] * rates[point["date"]],
            }
            for point in report["valueOverTime"]
        ],
        statement_funds=[
            {**fund, "amount": fund["amount"] * rates[fund["date"]]}
            for fund in report["statementFunds"]
        ],
        open_positions=[
            {**position, "fxRateToBase": position["fxRateToBase"] * rates.iloc[-1]}
            for position in report["openPositions"]
        ],
    )


def build_portfolio(
    value_over_time: List[Dict[str, Any]],
    statement_funds: List[Dict[str, Any]],
    open_positions: List[Dict[str, Any]],
) -> Dict[str, Any]:
    flows = [flow["amount"] for flow in get_cash_flows(statement_funds, "")]

    return {
        "valueOverTime": value_over_time,
        "statementFunds": statement_funds,
        "openPositions": open_positions,
        "cashReport": {
            "ending": value_over_time[-1]["cash"],
            "deposits": sum(f for f in flows if f > 0),
            "withdrawals": -sum(f for f in flows if f < 0),
        },
        "timeWeightedReturn": compute_time_weighted_return(
            value_over_time, statement_funds
        ),
    }


def get_opening_value(portfolio: Dict[str, Any]) -> float:
    first = portfolio["valueOverTime"][0]
    first_day_flows = sum(
        flow["amount"]
        for flow in get_cash_flows(portfolio["statementFunds"], "")
        if flow["date"] <= first["date"]
    )

    return round(first["total"] - first_day_flows, 2)


def merge_portfolios(portfolios: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    dates = sorted(
        {
            point["date"]
            for portfolio in portfolios.values()
            for point in portfolio["valueOverTime"]
        }
    )
    cash = pd.Series(0.0, index=dates)
    totals = {}

    for broker, portfolio in portfolios.items():
        values = pd.DataFrame(portfolio["valueOverTime"]).set_index("date")
        values = values.reindex(dates, method="ffill")
        opening_value = get_opening_value(portfolio)
        cash += values["cash"].fillna(0)
        totals[broker] = values["total"].fillna(opening_value or float("nan"))

    return build_portfolio(
        value_over_time=[
            {
                "date": day,
                "cash": cash[day],
                "total": sum(t[day] for t in totals.values() if pd.notna(t[day])),
                **{b: t[day] for b, t in totals.items() if pd.notna(t[day])},
            }
            for day in dates
        ],
        statement_funds=[f for p in portfolios.values() for f in p["statementFunds"]],
        open_positions=[o for p in portfolios.values() for o in p["openPositions"]],
    )


def build_overview(portfolios: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    combined = merge_portfolios(portfolios)
    summary = summarize_portfolio(combined)
    total = summary["value"]

    return {
        "summary": summary,
        "brokers": [
            {
                "broker": broker,
                "share": get_share(portfolio["valueOverTime"][-1]["total"], total),
                "summary": summarize_portfolio(portfolio),
            }
            for broker, portfolio in portfolios.items()
        ],
        "allocation": build_allocation(portfolios, total),
        "valueOverTime": combined["valueOverTime"],
        "timeWeightedReturn": combined["timeWeightedReturn"],
    }


def build_allocation(
    portfolios: Dict[str, Dict[str, Any]], total: float
) -> List[Dict[str, Any]]:
    amounts = defaultdict(float)

    for broker, portfolio in portfolios.items():
        for position in portfolio["openPositions"]:
            symbol = position["symbol"]
            name = symbol.rpartition(".")[0] if broker == "xtb" else symbol
            amounts[name] += position["positionValue"] * position["fxRateToBase"]

    return [
        {"name": name, "amount": round(amount, 2), "share": get_share(amount, total)}
        for name, amount in sorted(amounts.items(), key=lambda a: a[1], reverse=True)
    ]


def get_share(amount: float, total: float) -> float:
    return round(amount / total * 100, 2) if total else 0
