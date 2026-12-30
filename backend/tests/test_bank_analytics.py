import pandas as pd

from app.repositories.bank import insert_bank_records
from app.repositories.categories import insert_category, replace_ignored_phrases
from app.schemas.bank import BankFilters
from app.services.bank import (
    compute_categories_pie,
    compute_recurring_transactions,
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

    def recurring(self, **filters):
        return [
            (transaction.description, len(transaction.occurrences))
            for group in compute_recurring_transactions(BankFilters(**filters)).recurring
            for transaction in group.transactions
        ]


class SummaryTest(BankAnalyticsTest):
    def totals(self, **filters):
        summary = get_full_summary(BankFilters(**filters)).summary
        return (
            summary.total_income,
            summary.total_spent,
            summary.net_savings,
            summary.balance,
        )

    def test_empty_database(self):
        self.assertIsNone(get_full_summary())
        self.assertIsNone(compute_categories_pie())
        self.assertIsNone(get_bank_transactions())
        self.assertEqual(self.recurring(), [])

    def test_totals(self):
        self.add(("2026-05-01", "Salary", 100), ("2026-05-02", "Lidl", -30))
        self.assertEqual(self.totals(), (100, 30, 70, 1070))

    def test_money_back_lowers_the_spending_of_its_category(self):
        insert_category("Income", "Salary", ["employer"])
        self.add(
            ("2026-05-01", "Employer", 500),
            ("2026-05-02", "Lidl", -80),
            ("2026-05-12", "Lidl refund", 30),
        )
        self.assertEqual(self.totals(), (500, 50, 450, 1450))

        chart = get_full_summary(aggregate_days=7).chart_data
        self.assertEqual([p.inflow for p in chart], [500, 0, 30])
        self.assertEqual([p.outflow for p in chart], [80, 0, 0])

    def test_more_money_back_than_spent_counts_as_money_in(self):
        self.add(
            ("2026-05-01", "Lidl", -10),
            ("2026-05-02", "Lidl refund", 25),
            ("2026-05-03", "Unknown shop", -40),
            ("2026-05-04", "Unknown shop", 15),
            ("2026-05-05", "Employer", 100),
        )
        self.assertEqual(self.totals(), (115, 25, 90, 1090))
        self.assertEqual(compute_categories_pie().total_spent, 25)
        self.assertEqual(self.totals(category="Food"), (15, 0, 15, 1090))

    def test_own_transfers_are_neither_income_nor_spending(self):
        self.add(
            ("2026-05-01", "Employer", 100),
            ("2026-05-02", "Broker deposit", -60),
            ("2026-05-03", "Lidl", -10),
        )
        self.assertEqual(self.totals(), (100, 70, 30, 1030))

        replace_ignored_phrases(["broker"])
        self.assertEqual(self.totals(), (100, 10, 90, 1030))
        summary = get_full_summary(aggregate_days=30)
        self.assertEqual(summary.summary.own_transfers, -60)
        self.assertEqual([p.outflow for p in summary.chart_data], [10])
        self.assertEqual(compute_categories_pie().total_spent, 10)

    def test_an_account_counts_from_its_first_transaction(self):
        self.add(("2026-01-01", "Lidl", -10))
        self.add(("2026-03-01", "Lidl", -10), bank="ING_EUR", balance=500)
        chart = get_full_summary(aggregate_days=30).chart_data
        self.assertEqual([p.balance for p in chart], [990, 990, 1480])

    def test_names_accounts_without_recent_transactions(self):
        self.add(("2026-01-01", "Lidl", -10))
        self.add(("2026-02-05", "Lidl", -10), bank="ING_EUR")
        self.add(("2026-03-01", "Lidl", -10), bank="REV_RON")

        def outdated(**filters):
            summary = get_full_summary(BankFilters(**filters)).summary
            return [account.source for account in summary.outdated]

        self.assertEqual(outdated(), ["REV_EUR"])
        self.assertEqual(outdated(start_date="2026-03-01"), ["REV_EUR"])
        self.assertEqual(outdated(end_date="2026-02-05"), [])
        self.assertEqual(outdated(bank="ING_EUR"), [])

    def test_filters_change_the_totals_but_not_the_balance(self):
        self.add(("2026-05-01", "Lidl", -10), ("2026-05-02", "Unknown shop", -5))
        self.add(("2026-05-03", "Lidl", -20), bank="ING_EUR", balance=300)
        self.assertEqual(self.totals(category="Food"), (0, 30, -30, 1265))
        self.assertEqual(self.totals(description="unknown"), (0, 5, -5, 1265))
        self.assertEqual(self.totals(bank="ING_EUR"), (0, 20, -20, 280))
        self.assertIsNone(get_full_summary(BankFilters(category="Travel")))

    def test_dates_limit_the_totals_and_the_chart(self):
        self.add(
            ("2026-05-01", "Salary", 100),
            ("2026-05-02", "Lidl", -30),
            ("2026-05-03", "Lidl", -20),
        )
        summary = get_full_summary(BankFilters("2026-05-02", "2026-05-02"), 1)
        self.assertEqual(summary.summary.total_spent, 30)
        self.assertEqual([p.balance for p in summary.chart_data], [1070])
        self.assertIsNone(get_full_summary(BankFilters("2026-06-01", "2026-06-30")))

    def test_chart_ends_each_period_on_its_last_balance(self):
        for days_in_period, periods in ((1, 43), (7, 7), (30, 2)):
            with self.subTest(days_in_period=days_in_period):
                self.setUp()
                self.add(
                    *[("2026-05-04", f"A{i}", -1) for i in range(60)],
                    *[("2026-06-15", f"B{i}", -1) for i in range(60)],
                )
                chart = get_full_summary(aggregate_days=days_in_period).chart_data
                empty = periods - 2
                self.assertEqual([p.balance for p in chart], [940] * (empty + 1) + [880])
                self.assertEqual([p.outflow for p in chart], [60, *[0] * empty, 60])


class CategoriesTest(BankAnalyticsTest):
    def spending(self, **filters):
        return [
            (c.category, c.subcategory, c.value, c.percentage)
            for c in compute_categories_pie(BankFilters(**filters)).categories
        ]

    def test_shows_spending_after_money_back_largest_first(self):
        self.add(
            ("2026-05-01", "Unknown shop", -25),
            ("2026-05-02", "Lidl", -85),
            ("2026-05-03", "Lidl refund", 10),
            ("2026-05-04", "Unknown sender", 40),
        )
        self.assertEqual(
            self.spending(), [("Food", None, 75, 75), ("Other", None, 25, 25)]
        )

    def test_a_category_is_split_into_its_subcategories(self):
        insert_category("Food", "Restaurants", ["diner"])
        self.add(
            ("2026-05-01", "Diner", -30),
            ("2026-05-02", "Lidl", -10),
            ("2026-05-03", "Unknown shop", -5),
        )
        self.assertEqual(
            self.spending(category="Food"),
            [("Food", "Restaurants", 30, 75), ("Food", "Supermarkets", 10, 25)],
        )
        self.assertEqual(self.spending(category="Other"), [("Other", None, 5, 100)])
        self.assertIsNone(compute_categories_pie(BankFilters(category="Travel")))

    def test_leaves_out_categories_that_got_more_back(self):
        self.add(("2026-05-01", "Lidl", -10), ("2026-05-02", "Lidl refund", 15))
        self.assertEqual(self.spending(), [])
        self.assertEqual(self.spending(end_date="2026-05-01"), [("Food", None, 10, 100)])


class TransactionsTest(BankAnalyticsTest):
    def setUp(self):
        super().setUp()
        self.add(
            ("2026-05-01", "Lidl 100%", -1),
            ("2026-05-02", "Unknown shop", -2),
            ("2026-05-03", "Lidl", -3),
        )

    def amounts(self, order="asc", **filters):
        response = get_bank_transactions(BankFilters(**filters), order=order)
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
        self.assertIsNone(get_bank_transactions(BankFilters(description="_")))

    def test_search_ignores_accents_and_spaces(self):
        self.add(("2026-05-04", "MEGASTORE 12", -4), ("2026-05-05", "Café Ană", -5))
        for text in ("mega store", "megastore 12", "MegaStore"):
            self.assertEqual(self.amounts(description=text), [-4])
        for text in ("cafe ana", "CAFÉ", "ană"):
            self.assertEqual(self.amounts(description=text), [-5])

    def test_shows_a_short_name_next_to_the_full_description(self):
        self.add(("2026-05-04", "Transfer to Sam Doe | Description: rent", -4))
        [transaction] = get_bank_transactions(BankFilters("2026-05-04"))["transactions"]
        self.assertEqual(transaction["name"], "Sam Doe")
        self.assertEqual(
            transaction["description"], "Transfer to Sam Doe | Description: rent"
        )

    def test_pages_with_and_without_a_category(self):
        for category, expected, total in ((None, [-3], 3), ("Food", [-3], 2)):
            with self.subTest(category=category):
                response = get_bank_transactions(
                    BankFilters(category=category), page=total, page_size=1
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

    def test_a_price_change_does_not_hide_a_payment(self):
        for new_prices, expected in (([2000], (1000, 4)), ([2000, 2000], (2000, 2))):
            with self.subTest(new_prices=new_prices):
                self.setUp()
                prices = [1000] * 4 + new_prices
                self.add(
                    *[
                        (f"2026-0{m}-28", "Employer", price)
                        for m, price in enumerate(prices, start=1)
                    ]
                )
                [group] = compute_recurring_transactions().recurring
                [payment] = group.transactions
                self.assertEqual(
                    (payment.avg_amount, len(payment.occurrences)), expected
                )

    def test_a_raise_is_found_when_every_description_differs(self):
        prices = [1000, 1100, 1000, 1050, 2000, 2000]
        self.add(
            *[
                (f"2026-0{m}-28", f"Employer payment 28 0{m} 2026 {m * 7919}", price)
                for m, price in enumerate(prices, start=1)
            ]
        )
        [group] = compute_recurring_transactions().recurring
        [payment] = group.transactions
        self.assertEqual((payment.avg_amount, len(payment.occurrences)), (2000, 2))

    def test_a_new_price_is_not_averaged_with_a_long_history(self):
        months = [f"{y}-{m:02}-03" for y in (2025, 2026) for m in range(1, 13)][:14]
        prices = [-10] * 12 + [-15] * 2
        self.add(*[(day, "Netflix", price) for day, price in zip(months, prices)])
        [group] = compute_recurring_transactions().recurring
        self.assertEqual(group.transactions[0].avg_amount, -15)

    def test_one_odd_date_does_not_hide_a_subscription(self):
        days = ["2026-01-01", "2026-01-13", *[f"2026-0{m}-13" for m in range(2, 7)]]
        self.add(*[(day, "Insurer", -50) for day in days])
        self.assertEqual(self.recurring(), [("Insurer", 7)])

    def test_own_transfers_are_not_subscriptions(self):
        self.add(*[(f"2026-0{m}-03", "Broker", -100) for m in range(1, 5)])
        self.assertEqual(self.recurring(), [("Broker", 4)])
        replace_ignored_phrases(["broker"])
        self.assertEqual(self.recurring(), [])

    def test_a_short_period_shows_the_whole_subscription(self):
        self.add(
            *[(f"2026-0{m}-03", "Netflix", -12) for m in range(1, 7)],
            *[(f"2026-0{m}-01", "Hulu", -9) for m in range(1, 6)],
        )
        expected = [("Netflix", 6)]
        self.assertEqual(self.recurring(start_date="2026-06-01"), expected)
        self.assertEqual(self.recurring(start_date="2026-05-20"), expected)
        self.assertEqual(self.recurring(start_date="2026-06-04"), [])

    def test_filters_do_not_revive_a_cancelled_subscription(self):
        self.add(
            *[(f"2026-0{m}-03", "Netflix", -12) for m in range(1, 5)],
            ("2026-06-20", "Lidl", -5),
        )
        self.assertEqual(self.recurring(description="netflix"), [])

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
