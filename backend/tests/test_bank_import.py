import io
import unittest
from datetime import datetime
from unittest.mock import AsyncMock, patch

import pandas as pd
from openpyxl import Workbook

from app.constants.bank import INGRO_HEADER
from app.repositories.bank import get_bank_records
from app.repositories.categories import replace_ignored_phrases
from app.services.bank import (
    UnsupportedStatementError,
    get_bank_coverage,
    merge_order,
    parse_amount,
    parse_dates,
    process_bank_files,
)
from app.services.prices import PriceServiceError

from .support import DatabaseTestCase

REVOLUT_HEADER = (
    "Type,Product,Started Date,Completed Date,Description,"
    "Amount,Fee,Currency,State,Balance\n"
)
ING_HEADER = (
    "Date;Name / Description;Account;Counterparty;Code;Debit/credit;"
    "Amount (EUR);Transaction type;Notifications;Resulting balance;Tag\n"
)


def ron_rates(rates):
    async def get_rates(currencies, currency, dates):
        known = pd.Series(rates)
        known.index = pd.to_datetime(known.index)
        return {quoted: known.reindex(dates, method="ffill") for quoted in currencies}

    return patch("app.services.bank.get_exchange_rates", get_rates)


def revolut(
    day, description, amount, balance, started=None, product="Current", **kwargs
):
    return (
        f"CARD,{product},{started or day},{day},{description},"
        f'"{amount}",{kwargs.get("fee", 0)},{kwargs.get("currency", "EUR")},'
        f'COMPLETED,"{balance}"\n'
    )


def ing(day, description, amount, balance, direction="Debit"):
    return (
        f'{day};{description};A;B;C;{direction};"{amount}";Transfer;;"{balance}";\n'
    )


def upload(*contents, filename="statement.csv"):
    return process_bank_files(
        [{"filename": filename, "contents": c.encode()} for c in contents]
    )


def stored(*fields):
    records, _ = get_bank_records(page=None)
    return [tuple(record[field] for field in fields) for record in records]


class ParseAmountTest(unittest.TestCase):
    def test_reads_both_number_formats(self):
        cases = {
            "-1,234.56": -1234.56,
            "1.234,56": 1234.56,
            "12,50": 12.5,
            "12.5": 12.5,
            "1,234": 1234,
            "1.234.567,8": 1234567.8,
            "€ -5": -5,
            "1 234,50": 1234.5,
            "-0,5": -0.5,
            5.125: 5.125,
            7: 7,
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(parse_amount(value), expected)

    def test_refuses_values_without_a_number(self):
        for value in ("abc", "", "-", None, float("nan")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_amount(value)


class ParseDatesTest(unittest.TestCase):
    def assert_dates(self, values, expected):
        parsed = parse_dates(pd.Series(values))
        self.assertEqual(list(parsed.dt.strftime("%Y-%m-%d %H:%M")), expected)

    def test_reads_iso_and_compact_dates(self):
        self.assert_dates(["2026-06-05 10:30:00"], ["2026-06-05 10:30"])
        self.assert_dates([20260605], ["2026-06-05 00:00"])

    def test_reads_ambiguous_dates_as_day_first(self):
        self.assert_dates(
            ["05/06/2026 10:00", "28/06/2026 10:00"],
            ["2026-06-05 10:00", "2026-06-28 10:00"],
        )
        self.assert_dates(["5.6.2026"], ["2026-06-05 00:00"])

    def test_reads_month_first_when_the_values_require_it(self):
        self.assert_dates(
            ["05/06/2026", "05/28/2026"], ["2026-05-06 00:00", "2026-05-28 00:00"]
        )
        self.assert_dates(["5/6/2023  11:52:54 PM"], ["2023-05-06 23:52"])

    def test_names_the_unreadable_date(self):
        with self.assertRaisesRegex(ValueError, "'someday' is not a date"):
            parse_dates(pd.Series(["2026-06-05", "someday"]))
        with self.assertRaises(ValueError):
            parse_dates(pd.Series(["2026-06-05", None]))


class MergeOrderTest(unittest.TestCase):
    def test_places_new_transactions_around_known_ones(self):
        self.assertEqual(merge_order([], [1, 2]), [1, 2])
        self.assertEqual(merge_order([1, 2], [1, 2, 3]), [1, 2, 3])
        self.assertEqual(merge_order([2, 3], [1, 2]), [1, 2, 3])
        self.assertEqual(merge_order([1, 3], [1, 2, 3]), [1, 2, 3])
        self.assertEqual(merge_order([1, 2], [2]), [1, 2])


class RevolutImportTest(DatabaseTestCase):
    def test_subtracts_fees_and_skips_pending_rows(self):
        result = upload(
            REVOLUT_HEADER
            + revolut("2026-05-01 10:00:00", "Shop", "-1,234.56", "5,000.00", fee=1)
            + "CARD,Current,2026-05-02 10:00:00,,Pending,-5,0,EUR,PENDING,\n"
        )
        self.assertEqual(result, {"imported": 1, "ignored": 0, "duplicates": 0})
        self.assertEqual(stored("amount", "balance"), [(-1235.56, 5000.0)])

    @ron_rates({"2026-05-01": 0.2})
    def test_splits_currencies_and_converts_ron(self):
        upload(
            REVOLUT_HEADER
            + revolut("2026-05-01 10:00:00", "Euro", -5, 10)
            + revolut("2026-05-02 10:00:00", "Leu", -50, 100, currency="RON")
        )
        self.assertEqual(
            stored("source_bank", "amount", "balance"),
            [("REV_EUR", -5, 10), ("REV_RON", -10, 20)],
        )

    def test_a_day_keeps_its_rate_when_newer_rates_are_known(self):
        old = [
            revolut("2026-05-01 10:00:00", "Shop", -50, 950, currency="RON"),
            revolut("2026-05-02 10:00:00", "Cafe", -20, 930, currency="RON"),
        ]
        new = revolut("2026-05-03 10:00:00", "Taxi", -10, 920, currency="RON")
        rates = {"2026-04-30": 0.2, "2026-05-01": 0.25}
        with ron_rates(rates):
            upload(REVOLUT_HEADER + "".join(old))
        with ron_rates({**rates, "2026-05-02": 0.1, "2026-05-03": 0.5}):
            result = upload(REVOLUT_HEADER + "".join(old) + new)

        self.assertEqual(result, {"imported": 1, "ignored": 0, "duplicates": 2})
        self.assertEqual(
            stored("description", "amount", "balance"),
            [("Shop", -10, 190), ("Cafe", -5, 232.5), ("Taxi", -1, 92)],
        )

    def test_nothing_is_imported_without_exchange_rates(self):
        failure = AsyncMock(side_effect=PriceServiceError("Could not reach"))
        with patch("app.services.bank.get_exchange_rates", failure):
            with self.assertRaises(PriceServiceError):
                upload(
                    REVOLUT_HEADER
                    + revolut("2026-05-01 10:00:00", "Euro", -5, 10)
                    + revolut("2026-05-02 10:00:00", "Leu", -5, 10, currency="RON")
                )
        self.assertEqual(stored("description"), [])

    def test_skips_savings_accounts(self):
        result = upload(
            REVOLUT_HEADER
            + revolut("2026-05-01 10:00:00", "Shop", -10, 100)
            + revolut("2026-05-02 10:00:00", "Interest", 1, 501, product="Savings")
            + revolut("2026-05-03 10:00:00", "Shop", -10, 90)
        )
        self.assertEqual(result, {"imported": 2, "ignored": 1, "duplicates": 0})
        self.assertEqual(
            stored("source_bank", "unified_balance"),
            [("REV_EUR", 100), ("REV_EUR", 90)],
        )

    def test_follows_the_order_in_which_payments_completed(self):
        upload(
            REVOLUT_HEADER
            + revolut("2026-05-02 10:00:00", "Transfer", -10, 90)
            + revolut(
                "2026-05-03 10:00:00", "Card", -10, 80, started="2026-05-01 10:00:00"
            )
        )
        self.assertEqual(
            stored("description", "unified_balance"), [("Transfer", 90), ("Card", 80)]
        )

    def test_refuses_the_whole_upload_when_a_file_is_unreadable(self):
        good = REVOLUT_HEADER + revolut("2026-05-01 10:00:00", "Shop", -5, 10)
        bad_files = {
            "Revolut accounts in USD": revolut(
                "2026-05-02 10:00:00", "Shop", -5, 5, currency="USD"
            ),
            "'oops' is not an amount": revolut("2026-05-02 10:00:00", "A", "oops", 5),
            "'someday' is not a date": revolut("someday", "Shop", -5, 5),
            "has no transactions": "",
        }
        for message, rows in bad_files.items():
            with self.subTest(message=message):
                with self.assertRaisesRegex(UnsupportedStatementError, message):
                    upload(good, REVOLUT_HEADER + rows)
                self.assertEqual(stored("id"), [])

        with self.assertRaisesRegex(UnsupportedStatementError, "not a supported"):
            upload("a,b\n1,2\n")


class IngImportTest(DatabaseTestCase):
    def test_reads_debit_credit_and_a_missing_balance(self):
        upload(
            ING_HEADER
            + ing("20260501", "Rent", "1.234,56", "5.000,00")
            + ing("20260502", "Refund", "12,50", "", direction="Credit")
        )
        self.assertEqual(
            stored("description", "amount", "balance"),
            [("Rent", -1234.56, 5000.0), ("Refund", 12.5, None)],
        )

    def test_importing_a_missing_balance_twice_changes_nothing(self):
        statement = ING_HEADER + ing("20260502", "Refund", "12,50", "")
        upload(statement)
        result = upload(statement)
        self.assertEqual(result, {"imported": 0, "ignored": 0, "duplicates": 1})

    def test_orders_a_single_day_exported_newest_first(self):
        upload(
            ING_HEADER
            + ing("20260501", "Third", "10,00", "70,00")
            + ing("20260501", "Second", "10,00", "80,00")
            + ing("20260501", "First", "10,00", "90,00")
        )
        self.assertEqual(
            stored("description", "unified_balance"),
            [("First", 90), ("Second", 80), ("Third", 70)],
        )

    def test_overlapping_exports_keep_the_order_within_a_day(self):
        history = [
            ing(f"202604{day}", f"Day {day}", "1,00", f"{210 - day},00")
            for day in range(10, 21)
        ]
        first = ing("20260501", "First", "10,00", "180,00")
        second = ing("20260501", "Second", "10,00", "170,00")
        third = ing("20260501", "Third", "10,00", "160,00")
        fourth = ing("20260502", "Fourth", "10,00", "150,00")

        upload(ING_HEADER + second + first + "".join(reversed(history)))
        result = upload(ING_HEADER + fourth + third + second + first)

        self.assertEqual(result, {"imported": 2, "ignored": 0, "duplicates": 2})
        self.assertEqual(
            stored("description", "unified_balance")[-4:],
            [("First", 180), ("Second", 170), ("Third", 160), ("Fourth", 150)],
        )

    def test_importing_twice_changes_nothing(self):
        statement = ING_HEADER + "".join(
            ing("20260501", f"Payment {i}", "1,00", f"{i + 10},00") for i in range(4)
        )
        upload(statement)
        before = stored("id", "orig_index", "unified_balance")
        result = upload(statement)

        self.assertEqual(result, {"imported": 0, "ignored": 0, "duplicates": 4})
        self.assertEqual(stored("id", "orig_index", "unified_balance"), before)

    def test_skips_transfers_between_own_accounts(self):
        replace_ignored_phrases(["wise"])
        result = upload(
            ING_HEADER
            + ing("20260502", "Wise", "10,00", "80,00")
            + ing("20260501", "Shop", "10,00", "90,00")
        )
        self.assertEqual(result, {"imported": 1, "ignored": 1, "duplicates": 0})

    def test_sums_the_latest_balance_of_every_account(self):
        upload(
            ING_HEADER + ing("20260502", "Shop", "10,00", "90,00"),
            REVOLUT_HEADER
            + revolut("2026-05-01 10:00:00", "Shop", -5, 45)
            + revolut("2026-05-03 10:00:00", "Shop", -5, 40),
        )
        self.assertEqual(stored("unified_balance"), [(145,), (135,), (130,)])
        self.assertEqual(
            [(c.source, c.records, str(c.last_date)) for c in get_bank_coverage()],
            [("ING_EUR", 1, "2026-05-02"), ("REV_EUR", 2, "2026-05-03")],
        )


class IngRomaniaImportTest(DatabaseTestCase):
    def import_rows(self, rows):
        columns = ["Data", "Detalii tranzactie", "Debit", "Credit", "Balanta"]
        with patch(
            "app.services.bank.read_bank_file",
            return_value=pd.DataFrame(rows, columns=columns),
        ):
            return upload("", filename="statement.xls")

    @ron_rates({"2025-10-09": 0.2, "2025-10-10": 0.1})
    def test_converts_to_euro_and_ignores_rows_without_a_transaction(self):
        self.import_rows(
            [
                ["2025-10-10 00:00:00", "Mega Image", 50, None, 500],
                [None, "continued description", None, None, None],
                ["2025-10-11 00:00:00", "Salary", None, "1.000,00", 1500],
            ]
        )
        self.assertEqual(
            stored("description", "amount", "balance"),
            [("Mega Image", -10, 100), ("Salary", 100, 150)],
        )

    def test_refuses_a_statement_without_transactions(self):
        with self.assertRaisesRegex(UnsupportedStatementError, "no transactions"):
            self.import_rows([[None, "text", None, None, None]])

    def import_workbook(self, *rows, intro=4):
        workbook = Workbook()
        for row in [["Titular cont"]] * intro + [INGRO_HEADER, *rows, ["Signature"]]:
            workbook.active.append(row)
        content = io.BytesIO()
        workbook.save(content)

        return process_bank_files(
            [{"filename": "statement.xlsx", "contents": content.getvalue()}]
        )

    @ron_rates({"2026-05-01": 0.2})
    def test_reads_excel_with_any_number_of_lines_above_the_table(self):
        for intro in (3, 4):
            with self.subTest(intro):
                self.import_workbook(
                    [datetime(2026, 5, 3 + intro), "Shop", 50.0, None, 500.0],
                    intro=intro,
                )
        self.assertEqual(stored("amount", "balance"), [(-10, 100), (-10, 100)])

    @ron_rates({"2026-05-01": 0.2})
    def test_shows_who_was_paid_first(self):
        replace_ignored_phrases(["Constituire depozit"])
        settled = "Data finalizarii (decontarii): 02-05-2026"
        day = datetime(2026, 5, 2)
        result = self.import_workbook(
            [day, f"Constituire depozit{settled}\nIn contul:X", 100.0, None, 850.0],
            [
                day,
                "IncasareData: 02-05-2026\nOrdonator:Firm SRL\nDetalii:Sal\n:ary",
                None,
                1000.0,
                950.0,
            ],
            [
                day,
                f"Cumparare POS{settled}\nNumar card:1\nTranzactie la:Shop 12  RO",
                50.0,
                None,
                -50.0,
            ],
        )
        self.assertEqual(result, {"imported": 2, "ignored": 1, "duplicates": 0})
        self.assertEqual(
            stored("type", "description"),
            [
                (
                    "Cumparare POS",
                    f"Shop 12 RO | Cumparare POS {settled} "
                    "Numar card:1 Tranzactie la:Shop 12 RO",
                ),
                (
                    "Incasare",
                    "Firm SRL | Incasare Data: 02-05-2026 "
                    "Ordonator:Firm SRL Detalii:Salary",
                ),
            ],
        )

    def test_explains_which_files_to_use_instead(self):
        printed = (
            "Titular cont: A,,,,,,,\n"
            "Data,,,Detalii tranzactie,Debit,,Credit,Balanta\n"
        )
        with self.assertRaisesRegex(UnsupportedStatementError, "as Excel instead"):
            upload(printed)
        with self.assertRaisesRegex(UnsupportedStatementError, "Could not read"):
            upload("not a workbook", filename="statement.xlsx")
