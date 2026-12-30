import asyncio
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Tuple

import aiohttp
import pandas as pd

from ..constants.investments import (
    DATE_FMT,
    PRICES_MARGIN_DAYS,
    PRICES_TIMEOUT_SECONDS,
    PRICES_URL,
    PRICES_USER_AGENT,
    RATES_URL,
    YAHOO_SUFFIXES,
)


class PriceServiceError(RuntimeError):
    pass


def to_yahoo_symbol(symbol: str) -> str:
    ticker, _, market = symbol.rpartition(".")
    if not ticker or market not in YAHOO_SUFFIXES:
        raise PriceServiceError(f"No prices available for {symbol}")

    return ticker.replace(".", "-") + YAHOO_SUFFIXES[market]


def parse_closes(result: dict) -> Tuple[str, pd.Series]:
    meta = result["meta"]
    closes = pd.Series(
        result["indicators"]["quote"][0].get("close", []),
        index=pd.to_datetime(
            [t + meta["gmtoffset"] for t in result.get("timestamp", [])], unit="s"
        ).normalize(),
        dtype=float,
    ).dropna()
    closes = closes[~closes.index.duplicated(keep="last")]

    if meta["currency"] == "GBp":
        return "GBP", closes / 100

    return meta["currency"], closes


async def fetch_closes(
    session: aiohttp.ClientSession, symbol: str, start: date, end: date
) -> Tuple[str, pd.Series]:
    first = datetime.combine(
        start - timedelta(days=PRICES_MARGIN_DAYS), datetime.min.time(), timezone.utc
    )
    last = datetime.combine(
        end + timedelta(days=1), datetime.min.time(), timezone.utc
    )
    params = {
        "period1": int(first.timestamp()),
        "period2": int(last.timestamp()),
        "interval": "1d",
    }

    try:
        async with session.get(f"{PRICES_URL}/{symbol}", params=params) as resp:
            if resp.status == 404:
                raise PriceServiceError(f"No prices found for {symbol}")
            if resp.status != 200:
                raise PriceServiceError(f"Yahoo Finance error {resp.status}, try again")
            data = await resp.json()
    except (aiohttp.ClientError, asyncio.TimeoutError):
        raise PriceServiceError("Could not reach Yahoo Finance for prices, try again")

    return parse_closes(data["chart"]["result"][0])


def open_price_session() -> aiohttp.ClientSession:
    return aiohttp.ClientSession(
        headers={"User-Agent": PRICES_USER_AGENT},
        timeout=aiohttp.ClientTimeout(total=PRICES_TIMEOUT_SECONDS),
    )


async def get_exchange_rates(
    currencies: List[str], currency: str, dates: pd.DatetimeIndex
) -> Dict[str, pd.Series]:
    if not currencies:
        return {}

    start = (dates[0] - timedelta(days=PRICES_MARGIN_DAYS)).strftime(DATE_FMT)
    url = f"{RATES_URL}/{start}..{dates[-1].strftime(DATE_FMT)}"
    params = {"base": currency, "symbols": ",".join(currencies)}

    try:
        async with open_price_session() as session:
            async with session.get(url, params=params) as resp:
                if resp.status != 200:
                    raise PriceServiceError(
                        f"Exchange rate service error {resp.status}, try again"
                    )
                data = await resp.json()
    except (aiohttp.ClientError, asyncio.TimeoutError):
        raise PriceServiceError("Could not reach the exchange rate service, try again")

    quotes = pd.DataFrame.from_dict(data["rates"], orient="index").sort_index()
    quotes.index = pd.to_datetime(quotes.index)
    rates = (1 / quotes).reindex(dates, method="ffill")

    missing = [c for c in currencies if c not in rates or rates[c].isna().any()]
    if missing:
        raise PriceServiceError(
            f"No exchange rates from {', '.join(missing)} to {currency}"
        )

    return {quoted: rates[quoted] for quoted in currencies}


async def get_daily_prices(
    symbols: List[str], currency: str, dates: pd.DatetimeIndex
) -> Dict[str, pd.Series]:
    start, end = dates[0].date(), dates[-1].date()

    async with open_price_session() as session:
        quotes = await asyncio.gather(
            *(fetch_closes(session, to_yahoo_symbol(s), start, end) for s in symbols)
        )

    foreign = sorted({quoted for quoted, _ in quotes} - {currency})
    rate_by_currency = await get_exchange_rates(foreign, currency, dates)

    return {
        symbol: closes.reindex(dates, method="ffill")
        * rate_by_currency.get(quoted, 1)
        for symbol, (quoted, closes) in zip(symbols, quotes)
    }
