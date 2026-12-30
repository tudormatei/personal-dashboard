import pandas as pd

from app.repositories.bank import insert_bank_records
from app.repositories.categories import insert_category
from app.services.bank import (
    compute_categories_pie,
    compute_recurring_transactions,
    compute_top_categories,
    get_bank_transactions,
    get_full_summary,
    recalculate_unified_balances,
)

from .support import DatabaseTestCase


class BankAnalyticsTest(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        insert_category("Food", "Supermarkets", ["lidl"])

    def add(self, *rows, bank="REV_EUR", balance=1000, kind="CARD"):
        records = []
        for index, (day, description, amount) in enumerate(rows):
            balance += amount
            records.append(
                {
                    "Date": f"{day} 00:00:00",
                    "Description": description,
                    "Amount": amount,
                    "Balance": round(balance, 2),
                    "Type": kind,
                    "SourceBank": bank,
                    "orig_index": index,
                }
            )
        insert_bank_records(pd.DataFrame(records))
        recalculate_unified_balances()

    def recurring(self, **kwargs):
        return [
            (transaction.description, len(transaction.occurrences))
            for group in compute_recurring_transactions(**kwargs).recurring
            for transaction in group.transactions
        ]


class SummaryTest(BankAnalyticsTest):
    def test_empty_database(self):
        self.assertIsNone(get_full_summary(7))
        self.assertIsNone(compute_categories_pie(None, None, None))
        self.assertIsNone(compute_top_categories(None, None, None))
        self.assertIsNone(get_bank_transactions())
        self.assertEqual(self.recurring(), [])

    def test_totals(self):
        self.add(("2026-05-01", "Salary", 100), ("2026-05-02", "Lidl", -30))
        self.assertEqual(
            get_full_summary(7)["summary"],
            {"total_income": 100, "total_spent": 30, "net_savings": 70},
        )

    def test_dates_limit_the_totals_and_the_chart(self):
        self.add(
            ("2026-05-01", "Salary", 100),
            ("2026-05-02", "Lidl", -30),
            ("2026-05-03", "Lidl", -20),
        )
        summary = get_full_summary(1, "2026-05-02", "2026-05-02")
        self.assertEqual(summary["summary"]["total_spent"], 30)
        self.assertEqual([p["unified_balance"] for p in summary["chart_data"]], [1070])
        self.assertIsNone(get_full_summary(1, "2026-06-01", "2026-06-30"))

    def test_chart_ends_each_period_on_its_last_balance(self):
        for days_in_period in (1, 7, 30):
            with self.subTest(days_in_period=days_in_period):
                self.setUp()
                self.add(
                    *[("2026-05-04", f"A{i}", -1) for i in range(60)],
                    *[("2026-06-15", f"B{i}", -1) for i in range(60)],
                )
                chart = get_full_summary(days_in_period)["chart_data"]
                self.assertEqual([p["unified_balance"] for p in chart], [940, 880])
                self.assertEqual([p["outflow"] for p in chart], [60, 60])


class CategoriesTest(BankAnalyticsTest):
    def test_pie_counts_only_spending(self):
        self.add(
            ("2026-05-01", "Lidl", -75),
            ("2026-05-02", "Unknown shop", -25),
            ("2026-05-03", "Lidl refund", 10),
        )
        pie = compute_categories_pie(None, None, None)
        self.assertEqual(pie.total_spent, 100)
        self.assertEqual(
            {c.category: c.percentage for c in pie.categories},
            {"Food": 75, "Other": 25},
        )

    def top(self, start=None, end=None):
        response = compute_top_categories(start, end, None)
        return response.month, [
            (c.category, c.amount) for c in response.top_categories
        ]

    def test_top_categories_cover_the_latest_month(self):
        self.add(
            ("2026-02-25", "Lidl", -700),
            ("2026-03-03", "Lidl", -60),
            ("2026-03-05", "Unknown shop", -10),
            ("2026-03-10", "KLM refund", 20),
        )
        self.assertEqual(self.top(), ("2026-03", [("Food", 60), ("Other", 10)]))

    def test_the_range_limits_the_top_categories(self):
        self.add(
            ("2026-02-16", "Lidl", -30),
            ("2026-03-02", "Lidl", -100),
            ("2026-03-20", "Lidl", -10),
        )
        self.assertEqual(self.top("2026-02-10"), ("2026-03", [("Food", 110)]))
        self.assertEqual(self.top("2026-03-10"), ("2026-03", [("Food", 10)]))
        self.assertEqual(self.top(None, "2026-03-05"), ("2026-03", [("Food", 100)]))
        self.assertEqual(self.top(None, "2026-02-28"), ("2026-02", [("Food", 30)]))
        self.assertIsNone(compute_top_categories("2026-04-01", None, None))


class TransactionsTest(BankAnalyticsTest):
    def setUp(self):
        super().setUp()
        self.add(
            ("2026-05-01", "Lidl 100%", -1),
            ("2026-05-02", "Unknown shop", -2),
            ("2026-05-03", "Lidl", -3),
        )

    def amounts(self, **kwargs):
        response = get_bank_transactions(**kwargs)
        return [t["amount"] for t in response["transactions"]]

    def test_filters_and_sorts(self):
        self.assertEqual(self.amounts(order="desc"), [-3, -2, -1])
        self.assertEqual(self.amounts(order="asc", category="food"), [-1, -3])
        self.assertEqual(
            self.amounts(order="asc", start_date="2026-05-02", end_date="2026-05-02"),
            [-2],
        )

    def test_search_is_literal(self):
        self.assertEqual(self.amounts(order="asc", description="lidl"), [-1, -3])
        self.assertEqual(self.amounts(order="asc", description="0%"), [-1])
        self.assertIsNone(get_bank_transactions(order="asc", description="_"))

    def test_pages_with_and_without_a_category(self):
        for category, expected, total in ((None, [-3], 3), ("Food", [-3], 2)):
            with self.subTest(category=category):
                response = get_bank_transactions(
                    order="asc", category=category, page=total, page_size=1
                )
                self.assertEqual(
                    [t["amount"] for t in response["transactions"]], expected
                )
                self.assertEqual(response["pagination"]["total_pages"], total)


class RecurringTest(BankAnalyticsTest):
    def test_finds_a_monthly_payment_in_old_data(self):
        self.add(*[(f"2020-0{m}-03", "Netflix", -12) for m in range(1, 5)])
        self.assertEqual(self.recurring(), [("Netflix", 4)])

    def test_allows_a_skipped_month(self):
        self.add(*[(f"2026-0{m}-03", "Netflix", -12) for m in (1, 2, 3, 5, 6)])
        self.assertEqual(self.recurring(), [("Netflix", 5)])

    def test_matches_ing_card_payments_by_shop(self):
        def payment(day, shop):
            details = f"Cumparare POS Data: {day} Numar card:1 Tranzactie la:{shop}"
            return (day, f"{shop} | {details}", -12)

        self.add(
            *[payment(f"2026-0{m}-03", f"Netflix P{m}A{m}C RO") for m in range(1, 5)],
            *[payment(f"2026-0{m}-1{m}", f"Bakery {m} RO") for m in (1, 3)],
            *[payment(f"2026-04-0{d}", "Florist RO") for d in (4, 5)],
            bank="ING_RON",
            kind="Cumparare POS",
        )
        self.assertEqual([count for _, count in self.recurring()], [4])

    def test_keeps_different_transfers_from_one_person_apart(self):
        self.add(
            *[
                (f"2026-0{m}-03", f"Sam Doe | Description: {reason}", amount)
                for m in range(1, 5)
                for reason, amount in (("water bill", 9), ("gym membership", 24))
            ],
            bank="ING_EUR",
        )
        self.assertEqual(
            self.recurring(),
            [
                ("Sam Doe | Description: gym membership", 4),
                ("Sam Doe | Description: water bill", 4),
            ],
        )

    def test_counts_from_the_last_price_change(self):
        prices = [-5, -5, -5, -12, -12, -12]
        self.add(
            *[(f"2026-0{m}-03", "Netflix", p) for m, p in enumerate(prices, start=1)]
        )
        payment = compute_recurring_transactions().recurring[0].transactions[0]
        self.assertEqual((payment.avg_amount, len(payment.occurrences)), (-12, 3))

    def test_two_similar_purchases_are_not_a_subscription(self):
        self.add(("2026-03-01", "Dinner", -20), ("2026-03-31", "Dinner", -24))
        self.assertEqual(self.recurring(), [])

    def test_ignores_weekly_irregular_and_changing_payments(self):
        cases = {
            "weekly": [(f"2026-03-{d:02}", -12) for d in (1, 8, 15, 22)],
            "irregular": [("2026-01-01", -12), ("2026-01-15", -12), ("2026-02-28", -12)],
            "changing": [("2026-01-01", -5), ("2026-02-01", -50), ("2026-03-01", -90)],
        }
        for name, payments in cases.items():
            with self.subTest(name=name):
                self.setUp()
                self.add(*[(day, "Shop", amount) for day, amount in payments])
                self.assertEqual(self.recurring(), [])

    def test_hides_a_cancelled_subscription(self):
        self.add(
            *[(f"2026-0{m}-03", "Netflix", -12) for m in range(1, 5)],
            ("2026-06-20", "Lidl", -5),
        )
        self.assertEqual(self.recurring(), [])
