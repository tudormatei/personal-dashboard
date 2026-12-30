from datetime import datetime, timedelta, time
import os
from time import monotonic
from typing import Any, Dict, List
import aiohttp
import numpy as np
import pandas as pd
import xmltodict
import asyncio
from zoneinfo import ZoneInfo

from ..utils.formatting import iso_to_yyyymmdd, yyyymmdd_to_iso
from ..constants.investments import (
    ACCOUNT_INCEPTION,
    BASE_URL,
    DATE_FMT,
    FLEX_CACHE_SECONDS,
    FLEX_CASH_FLOW_TYPE,
    FLEX_IN_PROGRESS_CODE,
    FLEX_NO_STATEMENT_CODE,
    FLEX_VERSION,
    FULL_PRECISION_FIELDS,
    PROJECTION_PERCENTILES,
    TEXT_FIELDS,
    TRADING_DAYS_PER_MONTH,
)
from .trades import build_trades, remove_cancelled_funds


IBKR_TZ = ZoneInfo("America/New_York")

flex_reports = {}
flex_lock = asyncio.Lock()


class FlexReportError(RuntimeError):
    pass


def latest_available_flex_date(now: datetime | None = None):
    now = now.astimezone(IBKR_TZ) if now else datetime.now(IBKR_TZ)

    if now.time() < time(0, 15):
        return now.date() - timedelta(days=2)

    return now.date() - timedelta(days=1)


async def request_full_period(start_date: str, end_date: str):
    if not start_date and not end_date:
        return None

    start = max(
        datetime.strptime(start_date, DATE_FMT).date(),
        datetime.strptime(ACCOUNT_INCEPTION, DATE_FMT).date(),
    )
    end = datetime.strptime(end_date, DATE_FMT).date()

    max_end = latest_available_flex_date()
    if end > max_end:
        end = max_end

    if start > end:
        return None

    all_reports = []
    chunk_start = start

    while chunk_start <= end:
        chunk_end = min(chunk_start + timedelta(days=364), end)

        report = await get_flex_report(
            chunk_start.strftime(DATE_FMT), chunk_end.strftime(DATE_FMT)
        )
        if report:
            all_reports.append(report)

        chunk_start = chunk_end + timedelta(days=1)

    if not all_reports:
        return None

    return build_final_report(all_reports)


async def get_flex_report(start_date: str, end_date: str):
    async with flex_lock:
        requested_at, report = flex_reports.get((start_date, end_date), (0, None))
        if report and monotonic() - requested_at < FLEX_CACHE_SECONDS:
            return report

        report = await request_financial_data(start_date=start_date, end_date=end_date)
        if report:
            flex_reports[start_date, end_date] = (monotonic(), report)

        return report


async def request_financial_data(start_date, end_date):
    token = os.getenv("FLEX_TOKEN")
    query_id = os.getenv("QUERY_ID")
    if not token or not query_id:
        raise FlexReportError("Set FLEX_TOKEN and QUERY_ID in .env first")

    send_params = {"t": token, "q": query_id, "v": FLEX_VERSION}
    if start_date:
        send_params["fd"] = iso_to_yyyymmdd(start_date)
    if end_date:
        send_params["td"] = iso_to_yyyymmdd(end_date)

    headers = {"User-Agent": "Python/3.10"}

    async with aiohttp.ClientSession(headers=headers) as session:
        async with session.get(f"{BASE_URL}/SendRequest", params=send_params) as resp:
            send_text = await resp.text()
            send_data = xmltodict.parse(send_text)

        status = send_data["FlexStatementResponse"]["Status"]
        if status != "Success":
            error_code = send_data["FlexStatementResponse"].get("ErrorCode")
            if error_code == FLEX_NO_STATEMENT_CODE:
                print(f"No statement available for {start_date} → {end_date}")
                return None
            raise FlexReportError(get_flex_error(send_data))

        ref_code = send_data["FlexStatementResponse"]["ReferenceCode"]
        await asyncio.sleep(2)
        get_statement_params = send_params.copy()
        get_statement_params["q"] = ref_code
        for _ in range(10):
            async with session.get(
                f"{BASE_URL}/GetStatement", params=get_statement_params
            ) as resp:
                text = await resp.text()

            if "<FlexStatementResponse" not in text:
                return xmltodict.parse(text, postprocessor=type_converter)

            statement_data = xmltodict.parse(text)
            error_code = statement_data["FlexStatementResponse"].get("ErrorCode")
            if error_code != FLEX_IN_PROGRESS_CODE:
                raise FlexReportError(get_flex_error(statement_data))

            await asyncio.sleep(3)

        raise FlexReportError("IBKR did not finish the report in time, try again")


def get_flex_error(data: Dict[str, Any]) -> str:
    response = data["FlexStatementResponse"]
    message = response.get("ErrorMessage", "Unknown error")
    return f"IBKR error {response.get('ErrorCode', 'unknown')}: {message}"


def type_converter(path, key, value):
    if "date" in key.lower() or key in TEXT_FIELDS:
        return key, value

    if isinstance(value, str):
        if value.isdigit():
            return key, int(value)
        try:
            num = float(value)
            return key, num if key in FULL_PRECISION_FIELDS else round(num, 2)
        except ValueError:
            return key, value
    return key, value


def get_items(section: Dict[str, Any] | None, key: str) -> List[Dict[str, Any]]:
    if section is None:
        return []

    items = section[key]
    return items if isinstance(items, list) else [items]


def build_final_report(all_reports: List[Dict[str, Any]]) -> Dict[str, Any]:
    response = {
        "reports": len(all_reports),
        "fromDate": yyyymmdd_to_iso(
            all_reports[0]["FlexQueryResponse"]["FlexStatements"]["FlexStatement"][
                "@fromDate"
            ]
        ),
        "toDate": yyyymmdd_to_iso(
            all_reports[-1]["FlexQueryResponse"]["FlexStatements"]["FlexStatement"][
                "@toDate"
            ]
        ),
        "account": {"currency": None, "type": None, "id": None},
        "valueOverTime": [],
        "cashReport": {
            "starting": None,
            "ending": None,
            "deposits": None,
            "withdrawals": None,
        },
        "statementFunds": [],
        "openPositions": [],
        "trades": [],
        "cashTransactions": [],
    }

    # one time account info
    response["account"]["currency"] = all_reports[0]["FlexQueryResponse"][
        "FlexStatements"
    ]["FlexStatement"]["AccountInformation"]["@currency"]
    response["account"]["type"] = all_reports[0]["FlexQueryResponse"]["FlexStatements"][
        "FlexStatement"
    ]["AccountInformation"]["@accountType"]
    response["account"]["id"] = all_reports[0]["FlexQueryResponse"]["FlexStatements"][
        "FlexStatement"
    ]["AccountInformation"]["@accountId"]

    # one time open positions from last date
    open_positions = get_items(
        all_reports[-1]["FlexQueryResponse"]["FlexStatements"]["FlexStatement"][
            "OpenPositions"
        ],
        "OpenPosition",
    )
    for position in open_positions:
        response["openPositions"].append(
            {
                "currency": position["@currency"],
                "symbol": position["@symbol"],
                "description": position["@description"],
                "position": position["@position"],
                "markPrice": position["@markPrice"],
                "positionValue": position["@positionValue"],
                "costBasisPrice": position["@costBasisPrice"],
                "costBasisMoney": position["@costBasisMoney"],
                "percentOfNAV": position["@percentOfNAV"],
                "fxRateToBase": position["@fxRateToBase"],
            }
        )

    response["cashReport"]["starting"] = all_reports[0]["FlexQueryResponse"][
        "FlexStatements"
    ]["FlexStatement"]["CashReport"]["CashReportCurrency"]["@startingCash"]
    response["cashReport"]["ending"] = all_reports[-1]["FlexQueryResponse"][
        "FlexStatements"
    ]["FlexStatement"]["CashReport"]["CashReportCurrency"]["@endingCash"]
    response["cashReport"]["deposits"] = 0
    response["cashReport"]["withdrawals"] = 0

    flex_trades = []
    value_by_date = {}

    for report in all_reports:
        statement = report["FlexQueryResponse"]["FlexStatements"]["FlexStatement"]

        cash_report = statement["CashReport"]["CashReportCurrency"]
        response["cashReport"]["deposits"] += cash_report["@deposits"]
        response["cashReport"]["withdrawals"] += abs(cash_report["@withdrawals"])

        statement_funds = get_items(statement["StmtFunds"], "StatementOfFundsLine")
        for s in statement_funds:
            response["statementFunds"].append(
                {
                    "amount": s["@amount"],
                    "symbol": s["@symbol"],
                    "date": yyyymmdd_to_iso(s["@date"]),
                    "activityCode": s["@activityCode"],
                    "activityDescription": s["@activityDescription"],
                }
            )

        statement_trades = get_items(statement["Trades"], "Trade")
        flex_trades.extend(statement_trades)

        statement_cash_transaction = get_items(
            statement["CashTransactions"], "CashTransaction"
        )
        for c in statement_cash_transaction:
            response["cashTransactions"].append(
                {
                    "date": yyyymmdd_to_iso(c["@dateTime"]),
                    "amount": c["@amount"],
                    "type": get_cash_transaction_type(c),
                    "fxRateToBase": c["@fxRateToBase"],
                }
            )

        statement_equity = get_items(
            statement["EquitySummaryInBase"], "EquitySummaryByReportDateInBase"
        )
        for e in statement_equity:
            day = yyyymmdd_to_iso(e["@reportDate"])
            value_by_date[day] = {
                "date": day,
                "cash": e["@cash"],
                "total": e["@total"],
            }

    response["trades"] = build_trades(flex_trades)
    response["valueOverTime"] = [value_by_date[day] for day in sorted(value_by_date)]
    response["statementFunds"] = sorted(
        remove_cancelled_funds(response["statementFunds"]), key=lambda x: x["date"]
    )

    response["timeWeightedReturn"] = compute_time_weighted_return(
        response["valueOverTime"], response["statementFunds"]
    )
    response["summary"] = summarize_portfolio(response)

    return response


def get_cash_transaction_type(transaction: Dict[str, Any]) -> str:
    if transaction["@type"] != FLEX_CASH_FLOW_TYPE:
        return transaction["@type"]

    return "Deposit" if transaction["@amount"] > 0 else "Withdrawal"


def get_cash_flows(statement_funds, after_date: str) -> List[Dict[str, Any]]:
    return [
        {"date": s["date"], "amount": float(s["amount"])}
        for s in statement_funds
        if s.get("activityCode") in ("DEP", "WITH") and s["date"] > after_date
    ]


def summarize_portfolio(report: Dict[str, Any]) -> Dict[str, Any]:
    first, last = report["valueOverTime"][0], report["valueOverTime"][-1]
    cash_flows = get_cash_flows(report["statementFunds"], first["date"])
    profit_loss = sum(
        (p["positionValue"] - p["costBasisMoney"]) * p["fxRateToBase"]
        for p in report["openPositions"]
    )
    invested = last["total"] - profit_loss

    return {
        "profitLoss": round(profit_loss, 2),
        "value": last["total"],
        "returnPercent": (
            round(profit_loss / invested * 100, 2)
            if profit_loss and last["total"] and invested
            else None
        ),
        "cash": report["cashReport"]["ending"],
        "growthPercent": report["timeWeightedReturn"]["total"],
        "valueGrowth": round(
            last["total"] - first["total"] - sum(f["amount"] for f in cash_flows), 2
        ),
        "deposits": report["cashReport"]["deposits"],
        "withdrawals": report["cashReport"]["withdrawals"],
    }


def compute_time_weighted_return(value_over_time, statement_funds):
    value_over_time = sorted(value_over_time, key=lambda x: x["date"])
    cash_flows = sorted(
        get_cash_flows(statement_funds, value_over_time[0]["date"]),
        key=lambda x: x["date"],
    )

    twr = 1.0
    prev_value = float(value_over_time[0]["total"])
    cf_index = 0
    cf_len = len(cash_flows)

    twr_timeseries = [{"date": value_over_time[0]["date"], "twr": 0.0}]

    for i in range(1, len(value_over_time)):
        date = value_over_time[i]["date"]
        curr_value = float(value_over_time[i]["total"])

        deposited = 0.0
        withdrawn = 0.0
        while cf_index < cf_len and cash_flows[cf_index]["date"] <= date:
            amount = cash_flows[cf_index]["amount"]
            deposited += max(amount, 0)
            withdrawn += max(-amount, 0)
            cf_index += 1

        invested = prev_value + deposited
        prev_value = curr_value
        if invested <= 0:
            continue

        sub_return = (curr_value + withdrawn - invested) / invested
        twr *= 1 + sub_return

        twr_timeseries.append({"date": date, "twr": round((twr - 1) * 100, 2)})

    total_twr = (twr - 1) * 100
    return {"total": round(total_twr, 2), "series": twr_timeseries}


def run_monte_carlo_simulation(
    start_portolio_value,
    twr_series,
    monthly_deposit,
    monthly_withdrawal,
    days_ahead,
    sims,
    target_value,
):
    twr_df = pd.DataFrame(twr_series)
    twr_df["twr"] = twr_df["twr"].astype(float)
    twr_df["date"] = pd.to_datetime(twr_df["date"], format="%Y-%m-%d")
    twr_df.sort_values("date", inplace=True)

    twr_df["prev_twr"] = twr_df["twr"].shift(1, fill_value=0)
    twr_df["daily_return"] = (1 + twr_df["twr"] / 100) / (
        1 + twr_df["prev_twr"] / 100
    ) - 1
    daily_returns = twr_df["daily_return"].to_numpy()[1:]

    projection_dates = pd.bdate_range(
        twr_df["date"].iloc[-1] + pd.Timedelta(days=1), periods=days_ahead
    )
    values = np.full(sims, start_portolio_value, dtype=float)
    reached_target = np.zeros(sims, dtype=bool)
    baseline = start_portolio_value
    projection = []

    for day, projection_date in enumerate(projection_dates, start=1):
        is_month_end = day % TRADING_DAYS_PER_MONTH == 0
        net_flow = monthly_deposit - monthly_withdrawal if is_month_end else 0

        values = values * (1 + np.random.choice(daily_returns, size=sims)) + net_flow
        values = np.maximum(values, 0)
        baseline = max(baseline + net_flow, 0)

        if target_value:
            reached_target |= values >= target_value

        percentiles = np.percentile(values, PROJECTION_PERCENTILES)
        projection.append(
            {
                "date": projection_date.strftime(DATE_FMT),
                "baseline": round(baseline, 2),
                **{
                    f"p{p}": round(float(value), 2)
                    for p, value in zip(PROJECTION_PERCENTILES, percentiles)
                },
            }
        )

    goal_achievement = None
    if target_value:
        goal_achievement = {
            "targetValue": target_value,
            "successProbability": round(float(reached_target.mean()) * 100, 2),
        }

    return {
        "portfolioProjection": projection,
        "goalAchievement": goal_achievement,
    }
