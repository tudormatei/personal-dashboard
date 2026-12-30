import unittest
from datetime import date, datetime
from unittest.mock import AsyncMock, patch
from zoneinfo import ZoneInfo

import numpy as np

from app.services.investments import (
    FlexReportError,
    build_final_report,
    compute_time_weighted_return,
    flex_reports,
    get_items,
    latest_available_flex_date,
    request_financial_data,
    request_full_period,
    run_monte_carlo_simulation,
    type_converter,
)

SERVICE = "app.services.investments"


def values(*totals):
    return [{"date": f"2026-03-{i:02}", "total": t} for i, t in enumerate(totals, 1)]


def flow(day, amount):
    code = "DEP" if amount > 0 else "WITH"
    return {"date": f"2026-03-{day:02}", "amount": amount, "activityCode": code}


def statement(start, end, deposits=0, withdrawals=0, positions=None):
    return {
        "FlexQueryResponse": {
            "FlexStatements": {
                "FlexStatement": {
                    "@fromDate": start,
                    "@toDate": end,
                    "AccountInformation": {
                        "@currency": "USD",
                        "@accountType": "Individual",
                        "@accountId": "1",
                    },
                    "OpenPositions": positions,
                    "CashReport": {
                        "CashReportCurrency": {
                            "@startingCash": 10,
                            "@endingCash": 20,
                            "@deposits": deposits,
                            "@withdrawals": withdrawals,
                        }
                    },
                    "StmtFunds": None,
                    "Trades": None,
                    "CashTransactions": None,
                    "EquitySummaryInBase": {
                        "EquitySummaryByReportDateInBase": [
                            {"@reportDate": end, "@cash": 0, "@total": 110},
                            {"@reportDate": start, "@cash": 0, "@total": 100},
                        ]
                    },
                }
            }
        }
    }


class TimeWeightedReturnTest(unittest.TestCase):
    def total(self, *totals, flows=()):
        return compute_time_weighted_return(values(*totals), flows)["total"]

    def test_growth_without_cash_flows(self):
        self.assertEqual(self.total(1000, 1100, 1210), 21)

    def test_deposits_and_withdrawals_are_not_returns(self):
        self.assertEqual(self.total(1000, 1500, flows=[flow(2, 500)]), 0)
        self.assertEqual(self.total(1000, 600, flows=[flow(2, -400)]), 0)
        self.assertEqual(
            self.total(1000, 1000, flows=[flow(2, 300), flow(2, -300)]), 0
        )

    def test_flows_on_the_first_day_are_already_in_the_value(self):
        self.assertEqual(self.total(1000, 1100, flows=[flow(1, 1000)]), 10)

    def test_flow_on_a_day_without_a_value_counts_on_the_next_one(self):
        series = [values(1000)[0], {"date": "2026-03-04", "total": 1500}]
        result = compute_time_weighted_return(series, [flow(2, 500)])
        self.assertEqual(result["total"], 0)

    def test_return_survives_emptying_the_account(self):
        flows = [flow(3, -1000), flow(5, 500)]
        result = compute_time_weighted_return(
            values(1000, 1010, 0, 0, 500, 550), flows
        )
        self.assertAlmostEqual(result["total"], 10, places=2)
        self.assertEqual(result["series"][-1]["twr"], result["total"])


class MonteCarloTest(unittest.TestCase):
    def simulate(self, returns=(0, 1, 0.5, 1.5, 1), **kwargs):
        series = [
            {"date": f"2026-03-{i:02}", "twr": twr} for i, twr in enumerate(returns, 1)
        ]
        options = {
            "monthly_deposit": 0,
            "monthly_withdrawal": 0,
            "days_ahead": 42,
            "sims": 200,
            "target_value": None,
            **kwargs,
        }
        np.random.seed(1)
        return run_monte_carlo_simulation(1000, series, **options)

    def test_constant_value_with_deposits(self):
        result = self.simulate(returns=(0, 0, 0), monthly_deposit=100)
        projection = result["portfolioProjection"]
        self.assertEqual(len(projection), 42)
        self.assertEqual(projection[19]["p50"], 1000)
        self.assertEqual(projection[20]["p50"], 1100)
        self.assertEqual((projection[-1]["p5"], projection[-1]["baseline"]), (1200, 1200))
        self.assertIsNone(result["goalAchievement"])

    def test_portfolio_never_goes_below_zero(self):
        last = self.simulate(monthly_withdrawal=800)["portfolioProjection"][-1]
        self.assertEqual({last[k] for k in ("baseline", "p5", "p50", "p95")}, {0})

    def test_percentiles_are_ordered_and_dates_are_weekdays(self):
        for point in self.simulate()["portfolioProjection"]:
            percentiles = [point[f"p{p}"] for p in (5, 25, 50, 75, 95)]
            self.assertEqual(percentiles, sorted(percentiles))
            self.assertLess(date.fromisoformat(point["date"]).weekday(), 5)

    def test_goal_probability(self):
        for target, expected in ((500, 100), (1_000_000, 0)):
            with self.subTest(target=target):
                goal = self.simulate(target_value=target)["goalAchievement"]
                self.assertEqual(goal["successProbability"], expected)


class ReportTest(unittest.TestCase):
    def test_type_converter_keeps_names_and_dates_as_text(self):
        cases = {
            ("@symbol", "1810"): "1810",
            ("@description", "NAN"): "NAN",
            ("@reportDate", "20260101"): "20260101",
            ("@quantity", "5"): 5,
            ("@cash", "1.239"): 1.24,
            ("@markPrice", "1.23456"): 1.23456,
            ("@type", "Deposits"): "Deposits",
        }
        for (key, value), expected in cases.items():
            with self.subTest(key=key):
                self.assertEqual(type_converter(None, key, value), (key, expected))

    def test_get_items_accepts_none_one_or_many(self):
        self.assertEqual(get_items(None, "x"), [])
        self.assertEqual(get_items({"x": 1}, "x"), [1])
        self.assertEqual(get_items({"x": [1, 2]}, "x"), [1, 2])

    def test_combines_reports(self):
        report = build_final_report(
            [
                statement("20250101", "20251231", deposits=100, withdrawals=-30),
                statement("20260101", "20260301", deposits=50, withdrawals=-20),
            ]
        )
        self.assertEqual((report["fromDate"], report["toDate"]), ("2025-01-01", "2026-03-01"))
        self.assertEqual(report["cashReport"]["deposits"], 150)
        self.assertEqual(report["cashReport"]["withdrawals"], 50)
        self.assertEqual(
            [v["date"] for v in report["valueOverTime"]],
            ["2025-01-01", "2025-12-31", "2026-01-01", "2026-03-01"],
        )

    def test_a_day_in_two_reports_is_counted_once(self):
        report = build_final_report(
            [statement("20250101", "20251231"), statement("20251231", "20260301")]
        )
        self.assertEqual(
            [v["date"] for v in report["valueOverTime"]],
            ["2025-01-01", "2025-12-31", "2026-03-01"],
        )

    def test_deposits_and_withdrawals_are_named_apart(self):
        report = statement("20260101", "20260301")
        body = report["FlexQueryResponse"]["FlexStatements"]["FlexStatement"]
        body["CashTransactions"] = {
            "CashTransaction": [
                {
                    "@dateTime": "20260201",
                    "@amount": amount,
                    "@type": kind,
                    "@fxRateToBase": 1,
                }
                for amount, kind in (
                    (100, "Deposits/Withdrawals"),
                    (-40, "Deposits/Withdrawals"),
                    (2, "Dividends"),
                )
            ]
        }
        self.assertEqual(
            [t["type"] for t in build_final_report([report])["cashTransactions"]],
            ["Deposit", "Withdrawal", "Dividends"],
        )

    def test_latest_report_date_follows_new_york(self):
        new_york = ZoneInfo("America/New_York")
        cases = {(0, 5): date(2026, 3, 8), (0, 30): date(2026, 3, 9)}
        for (hour, minute), expected in cases.items():
            now = datetime(2026, 3, 10, hour, minute, tzinfo=new_york)
            with self.subTest(now=now):
                self.assertEqual(latest_available_flex_date(now), expected)


class SummaryTest(unittest.TestCase):
    def test_deposit_on_the_first_day_is_already_in_the_value(self):
        report = statement("20260301", "20260331", deposits=60)
        funds = {
            "@amount": 60,
            "@symbol": "",
            "@date": "20260301",
            "@activityCode": "DEP",
            "@activityDescription": "Deposit",
        }
        body = report["FlexQueryResponse"]["FlexStatements"]["FlexStatement"]
        body["StmtFunds"] = {"StatementOfFundsLine": funds}
        summary = build_final_report([report])["summary"]
        self.assertEqual(summary["valueGrowth"], 10)
        self.assertEqual(summary["deposits"], 60)
        self.assertEqual((summary["value"], summary["cash"]), (110, 20))
        self.assertIsNone(summary["returnPercent"])


class RequestPeriodTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        flex_reports.clear()
        self.addCleanup(flex_reports.clear)

    async def request(self, start, end, reports=None):
        request = AsyncMock(return_value=None, side_effect=reports)
        with (
            patch(f"{SERVICE}.request_financial_data", request),
            patch(
                f"{SERVICE}.latest_available_flex_date", return_value=date(2026, 3, 1)
            ),
        ):
            result = await request_full_period(start, end)
        return result, [tuple(call.kwargs.values()) for call in request.await_args_list]

    async def test_splits_long_periods_without_gaps(self):
        _, periods = await self.request("2020-01-01", "2030-01-01")
        self.assertEqual(
            periods, [("2024-09-01", "2025-08-31"), ("2025-09-01", "2026-03-01")]
        )

    async def test_skips_periods_without_a_report(self):
        report = statement("20250901", "20260301")
        result, _ = await self.request("2024-09-01", "2026-03-01", [None, report])
        self.assertEqual(result["reports"], 1)

    async def test_a_loaded_report_is_reused(self):
        report = statement("20260101", "20260201")
        period = ("2026-01-01", "2026-02-01")
        first, first_requests = await self.request(*period, [report])
        second, second_requests = await self.request(*period, [])
        self.assertEqual((len(first_requests), len(second_requests)), (1, 0))
        self.assertEqual(first, second)

    async def test_no_request_outside_the_available_period(self):
        for start, end in (("2026-03-02", "2026-03-05"), ("2020-01-01", "2020-02-01")):
            with self.subTest(start=start):
                self.assertEqual(await self.request(start, end), (None, []))

    async def test_missing_credentials_are_reported(self):
        with patch.dict("os.environ", {"FLEX_TOKEN": "", "QUERY_ID": ""}):
            with self.assertRaises(FlexReportError):
                await request_financial_data("2026-01-01", "2026-02-01")
