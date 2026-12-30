import unittest
from unittest.mock import AsyncMock, patch

import pandas as pd

from app.services.investments import FlexReportError
from app.services.overview import get_investments_overview
from app.services.xtb import NoXtbDataError

SERVICE = "app.services.overview"


def report(values, flows=(), positions=(), currency="EUR"):
    days = [day for day, _ in values]
    return {
        "fromDate": days[0],
        "toDate": days[-1],
        "account": {"currency": currency},
        "valueOverTime": [
            {"date": day, "cash": total / 10, "total": total} for day, total in values
        ],
        "statementFunds": [
            {
                "date": day,
                "amount": amount,
                "activityCode": "DEP" if amount > 0 else "WITH",
            }
            for day, amount in flows
        ],
        "openPositions": [
            {
                "symbol": symbol,
                "positionValue": value,
                "costBasisMoney": cost,
                "fxRateToBase": 1,
            }
            for symbol, value, cost in positions
        ],
    }


class OverviewTest(unittest.IsolatedAsyncioTestCase):
    async def overview(self, ibkr, xtb, rate=0.5):
        async def rates(currencies, currency, dates):
            return {quoted: pd.Series(rate, index=dates) for quoted in currencies}

        with (
            patch(f"{SERVICE}.request_full_period", AsyncMock(side_effect=[ibkr])),
            patch(f"{SERVICE}.request_xtb_period", AsyncMock(side_effect=[xtb])),
            patch(f"{SERVICE}.get_exchange_rates", AsyncMock(side_effect=rates)),
        ):
            return await get_investments_overview("2026-03-01", "2026-03-31")

    async def test_adds_brokers_that_end_on_different_days(self):
        result = await self.overview(
            report([("2026-03-02", 1000), ("2026-03-03", 1100)]),
            report([("2026-03-01", 90), ("2026-03-02", 100), ("2026-03-04", 110)]),
        )
        self.assertEqual(
            [(v["date"], v["total"]) for v in result["valueOverTime"]],
            [
                ("2026-03-01", 1090),
                ("2026-03-02", 1100),
                ("2026-03-03", 1200),
                ("2026-03-04", 1210),
            ],
        )
        self.assertEqual(result["summary"]["value"], 1210)
        self.assertEqual(result["summary"]["valueGrowth"], 120)
        self.assertEqual(
            [b["summary"]["valueGrowth"] for b in result["brokers"]], [100, 20]
        )
        self.assertEqual((result["fromDate"], result["toDate"]), ("2026-03-01", "2026-03-04"))

    async def test_a_new_account_is_a_deposit_and_not_growth(self):
        result = await self.overview(
            report([("2026-03-02", 1000), ("2026-03-05", 1000)]),
            report(
                [("2026-03-03", 0), ("2026-03-04", 300), ("2026-03-05", 300)],
                flows=[("2026-03-04", 300)],
            ),
        )
        self.assertEqual(result["summary"]["growthPercent"], 0)
        self.assertEqual(result["summary"]["valueGrowth"], 0)
        self.assertEqual(result["summary"]["deposits"], 300)
        self.assertNotIn("xtb", result["valueOverTime"][0])

    async def test_growth_adds_up_with_a_deposit_on_the_first_day(self):
        result = await self.overview(
            report(
                [("2026-03-02", 1000), ("2026-03-03", 1100)],
                flows=[("2026-03-02", 400)],
            ),
            report([("2026-03-01", 100), ("2026-03-02", 105), ("2026-03-03", 110)]),
        )
        self.assertEqual(result["summary"]["valueGrowth"], 110)
        self.assertEqual(result["summary"]["deposits"], 400)
        self.assertEqual(
            [b["summary"]["valueGrowth"] for b in result["brokers"]], [100, 10]
        )

    async def test_moving_money_between_brokers_is_not_growth(self):
        result = await self.overview(
            report(
                [("2026-03-02", 1000), ("2026-03-03", 600), ("2026-03-05", 600)],
                flows=[("2026-03-03", -400)],
            ),
            report(
                [("2026-03-02", 100), ("2026-03-05", 500)], flows=[("2026-03-05", 400)]
            ),
        )
        self.assertEqual(result["summary"]["growthPercent"], 0)
        self.assertEqual(result["summary"]["valueGrowth"], 0)

    async def test_same_fund_is_one_allocation_slice(self):
        result = await self.overview(
            report([("2026-03-02", 1000)], positions=[("VUAA", 600, 500), ("AAPL", 300, 300)]),
            report([("2026-03-02", 1000)], positions=[("VUAA.DE", 400, 450)]),
        )
        self.assertEqual(
            [(a["name"], a["amount"], a["share"]) for a in result["allocation"]],
            [("VUAA", 1000, 50), ("AAPL", 300, 15)],
        )
        self.assertEqual(result["summary"]["profitLoss"], 50)
        self.assertEqual([b["share"] for b in result["brokers"]], [50, 50])

    async def test_different_currencies_are_shown_in_euros(self):
        result = await self.overview(
            report(
                [("2026-03-02", 1000), ("2026-03-03", 1400)],
                flows=[("2026-03-03", 200)],
                positions=[("AAPL", 1000, 800)],
                currency="USD",
            ),
            report([("2026-03-02", 100), ("2026-03-03", 100)]),
        )
        summary = result["summary"]
        self.assertEqual(result["currency"], "EUR")
        self.assertEqual(
            [summary[k] for k in ("value", "profitLoss", "deposits", "valueGrowth")],
            [800, 100, 100, 100],
        )

    async def test_one_account_in_dollars_is_shown_in_euros(self):
        result = await self.overview(
            report([("2026-03-02", 1000)], currency="USD"), NoXtbDataError()
        )
        self.assertEqual((result["currency"], result["summary"]["value"]), ("EUR", 500))

    async def test_one_broker_can_be_empty_but_not_failing(self):
        ibkr = report([("2026-03-02", 1000)])
        result = await self.overview(ibkr, NoXtbDataError())
        self.assertEqual([b["broker"] for b in result["brokers"]], ["ibkr"])
        self.assertIsNone(await self.overview(None, None))
        with self.assertRaises(FlexReportError):
            await self.overview(FlexReportError(), report([("2026-03-02", 1)]))
