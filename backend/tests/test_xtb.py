import io
import unittest
import zipfile
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from zoneinfo import ZoneInfo

import pandas as pd
from openpyxl import Workbook

from app.repositories.xtb import get_xtb_operations
from app.services.prices import (
    PriceServiceError,
    get_exchange_rates,
    parse_closes,
    to_yahoo_symbol,
)
from app.services.xtb import (
    InvalidXtbExportError,
    NoXtbDataError,
    get_xtb_coverage,
    request_xtb_period,
)
from app.services.xtb_import import is_xtb_workbook, process_xtb_file

from .support import DatabaseTestCase

SYMBOL = "FUND.DE"
CASH_HEADER = [
    "Type",
    "Instrument",
    "Ticker",
    "Category",
    "Time",
    "Amount",
    "ID",
    "Comment",
    "Product",
    "Position ID",
]


def operation(op_id, kind, day, amount, comment="", symbol=None, hour=10):
    time = datetime.fromisoformat(f"{day}T{hour:02}:00:00")
    name = "Fund" if symbol else None
    return [kind, name, symbol, None, time, amount, op_id, comment, "My Trades", None]


def deposit(op_id, day, amount, **kwargs):
    kind = "Deposit" if amount > 0 else "Withdrawal"
    return operation(op_id, kind, day, amount, "id=1", **kwargs)


def buy(op_id, day, shares, price, symbol=SYMBOL):
    comment = f"OPEN BUY {shares} @ {price}"
    return operation(op_id, "Stock purchase", day, -shares * price, comment, symbol)


def sell(op_id, day, shares, price, symbol=SYMBOL):
    comment = f"CLOSE BUY {symbol} {shares}/{shares + 1} @ {price}"
    return operation(op_id, "Stocks/ETF sale", day, shares * price, comment, symbol)


def report(*operations, currency="EUR", account="1", cash_sheet="Cash Operations"):
    workbook = Workbook()
    cash = workbook.active
    cash.title = cash_sheet
    for row in (
        ["Account number", account],
        ["Cash Operations"],
        CASH_HEADER,
        *operations,
        ["Total", None, None, None, None, 0],
    ):
        cash.append(row)

    positions = workbook.create_sheet("Open Positions")
    positions.append(["Account number", account])
    positions.append(["Product", "Metric", "Amount", "Currency"])
    positions.append(["My Trades", "Open position value", 0, currency])

    content = io.BytesIO()
    workbook.save(content)
    content.seek(0)
    return content


def zipped(**files):
    content = io.BytesIO()
    with zipfile.ZipFile(content, "w") as archive:
        for name, file in files.items():
            archive.writestr(f"1/{name}.xlsx", file.getvalue())
    content.seek(0)
    return content


class XtbImportTest(DatabaseTestCase):
    def test_reads_trades_from_the_comment(self):
        process_xtb_file(
            report(
                sell(3, "2026-03-04", 1.5, 12),
                buy(2, "2026-03-03", 2.25, 10),
                deposit(1, "2026-03-02", 100),
            )
        )
        self.assertEqual(
            [(o.id, o.quantity, o.price, o.amount) for o in get_xtb_operations()],
            [(1, 0, 0, 100), (2, 2.25, 10, -22.5), (3, -1.5, 12, 18)],
        )

    def test_importing_again_only_adds_new_operations(self):
        first = [deposit(1, "2026-03-02", 100), buy(2, "2026-03-03", 1, 10)]
        self.assertEqual(
            process_xtb_file(report(*first)), {"imported": 2, "duplicates": 0}
        )
        self.assertEqual(
            process_xtb_file(report(first[1], sell(3, "2026-03-04", 1, 12))),
            {"imported": 1, "duplicates": 1},
        )

    def test_reads_every_report_in_a_zip(self):
        file = zipped(
            a=report(deposit(1, "2026-03-02", 100), account="1"),
            b=report(deposit(1, "2026-03-02", 50), account="2"),
        )
        self.assertEqual(process_xtb_file(file)["imported"], 2)

    def test_times_are_converted_from_utc(self):
        with patch("app.services.xtb_import.TIMEZONE", ZoneInfo("Europe/Amsterdam")):
            process_xtb_file(report(deposit(1, "2026-03-02", 100, hour=23)))
        [coverage] = get_xtb_coverage()
        self.assertEqual(str(coverage.first_date), "2026-03-03")

    def test_refuses_files_it_cannot_read(self):
        unknown_trade = operation(1, "Stock purchase", "2026-03-02", -5, "?", SYMBOL)
        missing_time = [*deposit(1, "2026-03-02", 100)]
        missing_time[4] = "soon"
        files = {
            "not a zip": io.BytesIO(b"hello"),
            "empty zip": zipped(),
            "other workbook": report(cash_sheet="Other"),
            "no operations": report(),
            "unknown trade": report(unknown_trade),
            "bad time": report(missing_time),
        }
        for name, file in files.items():
            with self.subTest(name), self.assertRaises(InvalidXtbExportError):
                process_xtb_file(file)
        self.assertEqual(get_xtb_operations(), [])

    def test_tells_reports_from_other_workbooks(self):
        self.assertTrue(is_xtb_workbook(report()))
        self.assertFalse(is_xtb_workbook(report(cash_sheet="transactions")))
        self.assertFalse(is_xtb_workbook(io.BytesIO(b"not a workbook")))

    def test_refuses_a_sale_without_its_purchase(self):
        with self.assertRaisesRegex(InvalidXtbExportError, "full period"):
            process_xtb_file(
                report(buy(1, "2026-03-02", 1, 10), sell(2, "2026-03-03", 2, 10))
            )
        self.assertEqual(get_xtb_operations(), [])

    def test_refuses_a_second_currency(self):
        process_xtb_file(report(deposit(1, "2026-03-02", 100)))
        with self.assertRaisesRegex(InvalidXtbExportError, "currencies"):
            process_xtb_file(
                report(deposit(2, "2026-03-02", 100), currency="USD", account="2")
            )


class XtbReportTest(DatabaseTestCase, unittest.IsolatedAsyncioTestCase):
    async def request(self, start, end, price=10.0):
        async def prices(symbols, currency, dates):
            return {symbol: pd.Series(price, index=dates) for symbol in symbols}

        with patch("app.services.xtb.get_daily_prices", AsyncMock(side_effect=prices)):
            return await request_xtb_period(start, end)

    async def test_full_period(self):
        process_xtb_file(
            report(
                deposit(1, "2026-03-02", 100),
                buy(2, "2026-03-03", 5, 8),
                operation(3, "Free funds interest", "2026-03-04", 1),
            )
        )
        result = await self.request("2020-01-01", "2026-03-04")

        self.assertEqual(
            [(v["date"], v["cash"], v["total"]) for v in result["valueOverTime"]],
            [
                ("2026-03-01", 0, 0),
                ("2026-03-02", 100, 100),
                ("2026-03-03", 60, 110),
                ("2026-03-04", 61, 111),
            ],
        )
        self.assertEqual(result["fromDate"], "2026-03-02")
        self.assertEqual(result["cashReport"]["deposits"], 100)
        self.assertEqual(result["timeWeightedReturn"]["total"], 11)
        self.assertEqual([t["buySell"] for t in result["trades"]], ["BUY"])
        self.assertEqual(
            [t["type"] for t in result["cashTransactions"]],
            ["Deposit", "Free funds interest"],
        )

    async def test_withdrawals_are_not_losses(self):
        process_xtb_file(
            report(deposit(1, "2026-03-02", 100), deposit(2, "2026-03-04", -40))
        )
        result = await self.request("2026-03-03", "2026-03-05")
        self.assertEqual(result["cashReport"]["deposits"], 0)
        self.assertEqual(result["cashReport"]["withdrawals"], 40)
        self.assertEqual(result["timeWeightedReturn"]["total"], 0)

    async def test_oldest_shares_are_sold_first(self):
        process_xtb_file(
            report(
                deposit(1, "2026-03-02", 100),
                buy(2, "2026-03-03", 2, 5),
                buy(3, "2026-03-04", 2, 8),
                sell(4, "2026-03-05", 3, 10),
            )
        )
        result = await self.request("2020-01-01", "2026-03-06")
        [position] = result["openPositions"]
        self.assertEqual(
            (position["position"], position["costBasisMoney"], position["positionValue"]),
            (1, 8, 10),
        )
        self.assertEqual(position["percentOfNAV"], round(10 / 114 * 100, 2))

    async def test_fractional_shares_sell_down_to_nothing(self):
        process_xtb_file(
            report(
                buy(1, "2026-03-02", 0.1, 10),
                buy(2, "2026-03-02", 0.2, 10),
                sell(3, "2026-03-03", 0.3, 10),
            )
        )
        result = await self.request("2020-01-01", "2026-03-04")
        self.assertEqual(result["openPositions"], [])

    async def test_parts_of_one_trade_are_shown_together(self):
        process_xtb_file(
            report(
                buy(1, "2026-03-02", 0.5, 10),
                buy(2, "2026-03-02", 2, 10),
                buy(3, "2026-03-02", 1, 11),
                sell(4, "2026-03-03", 0.5, 10),
                sell(5, "2026-03-03", 2, 10),
            )
        )
        result = await self.request("2020-01-01", "2026-03-04")
        self.assertEqual(
            [(t["buySell"], t["quantity"], t["netCash"]) for t in result["trades"]],
            [("BUY", 2.5, -25), ("BUY", 1, -11), ("SELL", -2.5, 25)],
        )
        self.assertEqual(
            [f["activityDescription"] for f in result["statementFunds"]],
            [f"Buy {SYMBOL}", f"Buy {SYMBOL}", f"Sell {SYMBOL}"],
        )

    async def test_tax_on_parts_of_one_sale_is_shown_together(self):
        process_xtb_file(
            report(
                deposit(1, "2026-03-02", 100),
                deposit(2, "2026-03-02", 50),
                operation(3, "RO tax", "2026-03-03", -1.12, "RO tax FUND.DE"),
                operation(4, "RO tax", "2026-03-03", -0.19, "RO tax FUND.DE"),
                operation(5, "RO tax", "2026-03-04", -1, "RO tax FUND.DE"),
            )
        )
        result = await self.request("2026-03-01", "2026-03-04")
        self.assertEqual(
            [(t["type"], t["amount"]) for t in result["cashTransactions"]],
            [("Deposit", 100), ("Deposit", 50), ("RO tax", -1.31), ("RO tax", -1)],
        )

    async def test_missing_prices_are_reported(self):
        process_xtb_file(report(buy(1, "2026-03-02", 1, 10)))
        with self.assertRaisesRegex(PriceServiceError, SYMBOL):
            await self.request("2020-01-01", "2026-03-04", price=float("nan"))

    async def test_periods_without_data(self):
        with self.assertRaises(NoXtbDataError):
            await self.request("2026-01-01", "2026-03-04")
        process_xtb_file(report(deposit(1, "2026-03-02", 100)))
        self.assertIsNone(await self.request("2026-01-01", "2026-02-01"))


class PricesTest(unittest.TestCase):
    def test_yahoo_symbols(self):
        cases = {"FUND.DE": "FUND.DE", "FUND.UK": "FUND.L", "BRK.B.US": "BRK-B"}
        for symbol, expected in cases.items():
            with self.subTest(symbol):
                self.assertEqual(to_yahoo_symbol(symbol), expected)
        for symbol in ("FUND.XX", "GOLD"):
            with self.subTest(symbol), self.assertRaises(PriceServiceError):
                to_yahoo_symbol(symbol)

    def test_pence_become_pounds_and_gaps_are_dropped(self):
        currency, closes = parse_closes(
            {
                "meta": {"currency": "GBp", "gmtoffset": 0},
                "timestamp": [1772438400, 1772524800, 1772611200, 1772640000],
                "indicators": {"quote": [{"close": [100, None, 250, 300]}]},
            }
        )
        self.assertEqual(currency, "GBP")
        self.assertEqual(
            {day.strftime("%Y-%m-%d"): value for day, value in closes.items()},
            {"2026-03-02": 1, "2026-03-04": 3},
        )


class ExchangeRatesTest(unittest.IsolatedAsyncioTestCase):
    async def rates(self, currencies, quotes, status=200):
        response = AsyncMock(status=status)
        response.json.return_value = {"rates": quotes}
        session = MagicMock()
        session.get.return_value.__aenter__.return_value = response
        opened = MagicMock()
        opened.__aenter__.return_value = session
        with patch("app.services.prices.open_price_session", return_value=opened):
            return await get_exchange_rates(
                currencies, "EUR", pd.date_range("2026-03-06", "2026-03-09")
            )

    async def test_weekends_use_the_last_known_rate(self):
        quotes = {
            "2026-03-06": {"RON": 5, "USD": 1.25},
            "2026-03-09": {"RON": 4, "USD": 1},
        }
        rates = await self.rates(["RON", "USD"], quotes)
        self.assertEqual(rates["RON"].tolist(), [0.2, 0.2, 0.2, 0.25])
        self.assertEqual(rates["USD"].tolist(), [0.8, 0.8, 0.8, 1])

    async def test_missing_rates_and_service_errors_are_reported(self):
        cases = {
            "late start": ({"2026-03-09": {"USD": 1}}, 200, "No exchange rates"),
            "other currency": ({"2026-03-05": {"RON": 5}}, 200, "from USD to EUR"),
            "unavailable": ({}, 503, "error 503"),
        }
        for name, (quotes, status, message) in cases.items():
            with self.subTest(name=name):
                with self.assertRaisesRegex(PriceServiceError, message):
                    await self.rates(["USD"], quotes, status)

    async def test_nothing_is_requested_without_foreign_currencies(self):
        self.assertEqual(await self.rates([], {}, 500), {})
