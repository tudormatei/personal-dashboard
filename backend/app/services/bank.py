import asyncio
from collections import defaultdict
from dataclasses import replace
from datetime import date, timedelta
import io
from typing import List, Optional
import pandas as pd
import csv
import os
import re
import zipfile
from rapidfuzz import fuzz
import numpy as np
import xlrd

from ..schemas.coverage import ImportCoverage
from ..schemas.bank import (
    BankFilters,
    CashFlowPoint,
    CategoriesPieResponse,
    CategoryBreakdown,
    RecurringCategoryGroup,
    RecurringResponse,
    RecurringTransaction,
    RecurringTransactionPoint,
    SummaryResponse,
    SummaryTotals,
)

from ..repositories.bank import (
    fetch_bank_coverage,
    get_all_banks,
    get_bank_records,
    insert_bank_records,
    update_transaction_order,
    update_unified_balances,
)

from ..constants.health import AVERAGE_DAYS_PER_MONTH
from ..constants.bank import (
    CASH_FLOW_PERIODS,
    DEFAULT_SUMMARY_AGGREGATION_DAYS,
    INGRO_CARD_PAYMENT,
    INGRO_DETAILS,
    INGRO_HEADER,
    INGRO_PAYEE,
    MAX_PAYMENT_DRIFT_DAYS,
    MAX_PRICE_DIFFERENCE,
    MIN_MONTHLY_SHARE,
    MIN_PAYMENTS_AT_PRICE,
    MIN_RECURRING_PAYMENTS,
    NUMBER_INGNL_COLUMNS,
    NUMBER_INGRO_COLUMNS,
    NUMBER_REVOLUT_COLUMNS,
    OUTDATED_AFTER_DAYS,
    OWN_TRANSFERS,
    REVOLUT_BANKS,
    REVOLUT_MAIN_PRODUCT,
    STATEMENT_TIME_FORMATS,
    STORED_CURRENCY,
    UNCATEGORIZED,
    Bank,
)
from .categories import categorize_transactions, suggest_word, without_accents
from .prices import get_exchange_rates


class UnsupportedStatementError(ValueError):
    pass


def process_bank_files(files: List[dict]):
    statements = []

    for f in files:
        filename = f.get("filename") or "unknown"

        try:
            df = read_bank_file(filename, f["contents"])
        except (ValueError, xlrd.XLRDError, zipfile.BadZipFile) as e:
            raise UnsupportedStatementError(f"Could not read '{filename}': {e}")

        if df.empty:
            raise UnsupportedStatementError(f"'{filename}' has no transactions")

        accounts = split_by_account(df)
        if not accounts:
            raise UnsupportedStatementError(describe_unsupported(filename, df))

        try:
            statements.extend(clean_bank_statements(accounts))
        except ValueError as e:
            raise UnsupportedStatementError(f"Could not read '{filename}': {e}")

    normalized_statements = [
        normalize_bank_dataframe(filter_bank_records(statement))
        for statement in statements
    ]

    inserted_rows = sum(map(save_statement, normalized_statements))
    recalculate_unified_balances()

    kept_rows = sum(map(len, normalized_statements))

    return {
        "imported": inserted_rows,
        "ignored": sum(map(len, statements)) - kept_rows,
        "duplicates": kept_rows - inserted_rows,
    }


def describe_unsupported(filename: str, df: pd.DataFrame) -> str:
    if df.isin(INGRO_HEADER).any(axis=None):
        return (
            f"'{filename}' is a printed ING statement, "
            "export the transactions as Excel instead"
        )
    if filename.lower().endswith(".xlsx"):
        return f"'{filename}' is not an ING statement or an XTB report in English"

    return f"'{filename}' is not a supported bank statement"


def transaction_key(date, description, amount, balance) -> tuple:
    return date, description, amount, None if pd.isna(balance) else balance


def merge_order(stored: List[int], statement: List[int]) -> List[int]:
    merged = list(stored)
    position = next((merged.index(i) for i in statement if i in merged), len(merged))

    for transaction_id in statement:
        if transaction_id in merged:
            position = merged.index(transaction_id) + 1
        else:
            merged.insert(position, transaction_id)
            position += 1

    return merged


def without_stored_rows(statement: pd.DataFrame, stored: List[dict]) -> pd.DataFrame:
    without_balance = {
        (record["date"], record["description"], record["amount"])
        for record in stored
        if record["balance"] is None
    }
    keys = zip(statement["Date"], statement["Description"], statement["Amount"])
    is_stored = np.array([key in without_balance for key in keys], dtype=bool)
    return statement[~(statement["Balance"].isna() & is_stored)]


def save_statement(statement: pd.DataFrame) -> int:
    if statement.empty:
        return 0

    source_bank = statement["SourceBank"].iloc[0]
    stored, _ = get_bank_records(source_bank=source_bank, page=None)
    inserted_rows = insert_bank_records(without_stored_rows(statement, stored))
    records, _ = get_bank_records(source_bank=source_bank, page=None)

    ids = {
        transaction_key(r["date"], r["description"], r["amount"], r["balance"]): r["id"]
        for r in records
    }
    stored_by_date = defaultdict(list)
    for record in stored:
        stored_by_date[record["date"]].append(record["id"])

    statement_by_date = defaultdict(list)
    for key in zip(
        statement["Date"],
        statement["Description"],
        statement["Amount"],
        statement["Balance"],
    ):
        statement_by_date[key[0]].append(ids[transaction_key(*key)])

    update_transaction_order(
        [
            (position, transaction_id)
            for date, transaction_ids in statement_by_date.items()
            for position, transaction_id in enumerate(
                merge_order(stored_by_date[date], transaction_ids)
            )
        ]
    )

    return inserted_rows


def get_bank_coverage() -> List[ImportCoverage]:
    return [
        ImportCoverage(
            source=source, records=records, first_date=first_date, last_date=last_date
        )
        for source, records, first_date, last_date in fetch_bank_coverage()
    ]


def parse_amount(value) -> float:
    if isinstance(value, (int, float)) and not pd.isna(value):
        return float(value)

    text = re.sub(r"[^\d.,-]", "", "" if pd.isna(value) else str(value))
    separator = max(text.rfind("."), text.rfind(","))
    has_decimals = separator >= 0 and len(text) - separator - 1 != 3

    whole = text[:separator] if has_decimals else text
    decimals = text[separator + 1 :] if has_decimals else ""

    try:
        return float(f"{re.sub('[.,]', '', whole)}.{decimals}")
    except ValueError:
        raise ValueError(f"'{value}' is not an amount")


def parse_dates(dates: pd.Series) -> pd.Series:
    if pd.api.types.is_datetime64_any_dtype(dates) and dates.notna().all():
        return dates

    text = dates.astype(str).str.strip().str.replace(r"\s+", " ", regex=True)

    if text.str.match(r"\d{8}$").any():
        formats = ["%Y%m%d"]
    elif text.str.match(r"\d{4}-").any():
        formats = ["ISO8601"]
    else:
        text = text.str.replace(
            r"^(\d{1,2})[.-](\d{1,2})[.-]", r"\1/\2/", regex=True
        )
        date_formats = ["%d/%m/%Y", "%m/%d/%Y"]
        if text.str.contains(r"[AP]M$", case=False).any():
            date_formats.reverse()
        formats = [
            date_format + time_format
            for date_format in date_formats
            for time_format in STATEMENT_TIME_FORMATS
        ]

    parsed = min(
        (pd.to_datetime(text, format=f, errors="coerce") for f in formats),
        key=lambda result: result.isna().sum(),
    )
    if parsed.isna().any():
        raise ValueError(f"'{text[parsed.isna()].iloc[0]}' is not a date")

    return parsed


def is_newest_first(df: pd.DataFrame) -> bool:
    if df.empty:
        return False

    first_date, last_date = df["Date"].iloc[0], df["Date"].iloc[-1]
    if first_date != last_date:
        return first_date > last_date

    balance_steps = df["Balance"].diff()
    oldest_first_steps = np.isclose(balance_steps, df["Amount"]).sum()
    newest_first_steps = np.isclose(-balance_steps, df["Amount"].shift()).sum()
    return bool(newest_first_steps > oldest_first_steps)


def read_bank_file(filename: str, content: bytes) -> pd.DataFrame:
    ext = os.path.splitext(filename)[1].lower()

    if ext in {".xls", ".xlsx"}:
        return read_excel_statement(content)

    try:
        return pd.read_csv(io.BytesIO(content), sep=None, engine="python")
    except pd.errors.ParserError:
        sample = content[:2048].decode("utf-8", errors="ignore")
        try:
            dialect = csv.Sniffer().sniff(sample)
            sep = dialect.delimiter
        except Exception:
            sep = ";"
        return pd.read_csv(io.BytesIO(content), sep=sep, engine="python")


def read_excel_statement(content: bytes) -> pd.DataFrame:
    sheet = pd.read_excel(io.BytesIO(content), header=None)
    header_rows = sheet.index[sheet.isin(["Debit"]).any(axis=1)]
    if header_rows.empty:
        return sheet

    header = header_rows[0]
    table = sheet.iloc[header + 1 :].reset_index(drop=True)
    return table.set_axis(list(sheet.iloc[header]), axis=1)


def split_ing_details(details: str) -> tuple[str, str]:
    text = details.replace("\n:", "")
    parts = re.fullmatch(INGRO_DETAILS, text, re.DOTALL)
    if not parts:
        return "", " ".join(text.split())

    kind, rest = parts.groups()
    payee = re.search(INGRO_PAYEE, rest)
    description = f"{payee[1]} | {kind} {rest}" if payee else f"{kind} | {rest}"

    return kind.strip(), " ".join(description.split())


def recalculate_unified_balances():
    records, _ = get_bank_records(page=None, page_size=None)
    latest_balance = {}
    updates = []

    for record in records:
        if record["balance"] is not None:
            latest_balance[record["source_bank"]] = record["balance"]
        updates.append((round(sum(latest_balance.values()), 2), record["id"]))

    update_unified_balances(updates)


def filter_bank_records(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["SourceBank"].isin(Bank.__members__)]


def clean_bank_statements(statements):
    # revolut:
    # remove columns "Product", "Started Date", "Currency", "State", "Fee"
    # remove rows where balance is not there
    # rename "Completed Date" column to "Date", the balance follows the completed order
    # conver the date column to be just date format iso so YYYY-MM-DD, original its like this format "5/28/2023  11:52:54 AM"

    # ing ro:
    # rename column "Data" to "Date"
    # parse the datatime into just date iso format YYYY-MM-DD, original its like this format "2025-10-10 00:00:00"
    # rename column "Detalii tranzactie" to "Description"
    # combine the column "Debit" and "Credit" into a single column "Amount" debit is positive amount and credit is negative - one row will never have both set
    # rename column "Balanta" to "Balance"

    # ing nl:
    # rename column "Name / Description" to "Description"
    # remove columns "Account", "Counterparty", "Code", "Tag"
    # rename column "Amount (EUR)" to "Amount" - if on that specific row the column "Debit/credit" says "Debit" or "Credit" you do - for the amout or + respectively
    # delete column "Debit/credit"
    # rename column "Transaction type" to "Type"
    # rename column "Resulting balance" to "Balance"
    # take whatever is in column "Notifications" and append it to the "Description"
    # delete column "Notifications"
    # convert date yyyymmdd to yyyy-mm-dd

    # for ing ro and revolut ron we normalize to eur, so base currency is eur

    cleaned = []

    for bank, df in statements:
        if bank in {Bank.REV_EUR, Bank.REV_RON}:
            if "Fee" in df.columns:
                fees = df["Fee"].fillna(0).map(parse_amount)
                df["Amount"] = df["Amount"].map(parse_amount) - fees

            cols_to_drop = ["Product", "Started Date", "Currency", "State", "Fee"]
            df = df.drop(
                columns=[c for c in cols_to_drop if c in df.columns], errors="ignore"
            )

            if "Balance" in df.columns:
                df = df[df["Balance"].notna()]

            df = df.rename(columns={"Completed Date": "Date"})

        elif bank == Bank.ING_RON:
            rename_map = {
                "Data": "Date",
                "Detalii tranzactie": "Description",
                "Balanta": "Balance",
            }
            df = df.rename(columns=rename_map)

            debit_col, credit_col = "Debit", "Credit"
            has_amount = df[debit_col].notna() | df[credit_col].notna()
            df = df[df["Date"].notna() & has_amount].copy()
            if df.empty:
                raise ValueError("it has no transactions")
            df[["Type", "Description"]] = [
                split_ing_details(str(details)) for details in df["Description"]
            ]

            df["Amount"] = df.apply(
                lambda row: (
                    -parse_amount(row[debit_col])
                    if pd.notna(row[debit_col])
                    else parse_amount(row[credit_col])
                ),
                axis=1,
            )

        elif bank == Bank.ING_EUR:
            cols_to_drop = ["Account", "Counterparty", "Code", "Tag"]
            df = df.drop(
                columns=[c for c in cols_to_drop if c in df.columns], errors="ignore"
            )

            rename_map = {
                "Name / Description": "Description",
                "Amount (EUR)": "Amount",
                "Transaction type": "Type",
                "Resulting balance": "Balance",
            }
            df = df.rename(columns=rename_map)

            if "Debit/credit" in df.columns and "Amount" in df.columns:

                def adjust_amount(row):
                    amt = parse_amount(row["Amount"])

                    if pd.isna(row["Debit/credit"]):
                        return amt
                    dc = str(row["Debit/credit"]).strip().lower()
                    if dc == "debit":
                        return -abs(amt)
                    elif dc == "credit":
                        return abs(amt)
                    else:
                        return amt

                df["Amount"] = df.apply(adjust_amount, axis=1)
                df = df.drop(columns=["Debit/credit"])

            if "Notifications" in df.columns:
                df["Description"] = df.apply(
                    lambda row: (
                        f"{row['Description']} | {row['Notifications']}"
                        if pd.notna(row["Notifications"])
                        else row["Description"]
                    ),
                    axis=1,
                )
                df = df.drop(columns=["Notifications"])

        df["Date"] = parse_dates(df["Date"])
        df["Amount"] = df["Amount"].map(parse_amount)
        df["Balance"] = df["Balance"].map(parse_amount, na_action="ignore")

        # this is used just to preserve csv order in case the csv doesnt contain a time component
        # its annoying cause some csv have earliest date first or most recent one first so we have to flip
        if is_newest_first(df):
            df = df.iloc[::-1].reset_index(drop=True)
        df["orig_index"] = range(len(df))

        if bank in {Bank.ING_RON, Bank.REV_RON}:
            rates = get_previous_day_rates("RON", df["Date"])
            df[["Amount", "Balance"]] = df[["Amount", "Balance"]].mul(rates, axis=0)

        cleaned.append(df)

    return cleaned


def get_previous_day_rates(currency: str, dates: pd.Series) -> np.ndarray:
    days = dates.dt.normalize() - timedelta(days=1)
    period = pd.date_range(days.min(), days.max())
    rates = asyncio.run(get_exchange_rates([currency], STORED_CURRENCY, period))

    return rates[currency].reindex(days).to_numpy()


def normalize_bank_dataframe(df: pd.DataFrame):
    df = df.copy()

    # make sure transactions are in the cronological order, we also store the index in db so we can "save" the order
    df = df.sort_values(by=["Date", "orig_index"]).reset_index(drop=True)
    df["Date"] = df["Date"].dt.strftime("%Y-%m-%d %H:%M:%S")

    df["Description"] = df["Description"].fillna("").astype(str).str.strip()
    df["Type"] = df["Type"].fillna("").astype(str).str.strip()
    df["SourceBank"] = df["SourceBank"].astype(str).str.strip()
    df["Amount"] = df["Amount"].astype(float).round(2)
    df["Balance"] = df["Balance"].astype(float).round(2)

    return df


def revolut_source(currency: str, product: str) -> str:
    bank = REVOLUT_BANKS[currency].name
    if product == REVOLUT_MAIN_PRODUCT:
        return bank

    return f"{bank}_{product.replace(' ', '_')}"


def split_by_account(df: pd.DataFrame) -> List[tuple[Bank, pd.DataFrame]]:
    length_columns = len(df.columns)

    if length_columns == NUMBER_INGRO_COLUMNS and "Debit" in df.columns:
        return [(Bank.ING_RON, df.assign(SourceBank=Bank.ING_RON.name))]
    if length_columns == NUMBER_INGNL_COLUMNS and "Date" in df.columns:
        return [(Bank.ING_EUR, df.assign(SourceBank=Bank.ING_EUR.name))]
    if length_columns == NUMBER_REVOLUT_COLUMNS and "Currency" in df.columns:
        currencies = df["Currency"].astype(str).str.upper()
        unsupported = set(currencies) - set(REVOLUT_BANKS)
        if unsupported:
            raise UnsupportedStatementError(
                f"Revolut accounts in {', '.join(sorted(unsupported))} are not supported"
            )
        products = df["Product"].fillna(REVOLUT_MAIN_PRODUCT).astype(str).str.upper()
        return [
            (
                REVOLUT_BANKS[currency],
                rows.assign(SourceBank=revolut_source(currency, product)),
            )
            for (currency, product), rows in df.groupby([currencies, products])
        ]

    return []


def search_text(text: str) -> str:
    return "".join(without_accents(text).casefold().split())


def filter_transactions(df: pd.DataFrame, filters: BankFilters) -> pd.DataFrame:
    if filters.category:
        df = df[df["category"].str.lower() == filters.category.lower()]
    if filters.subcategory:
        df = df[df["subcategory"].str.lower() == filters.subcategory.lower()]
    if filters.description:
        descriptions = df["description"].fillna("").map(search_text)
        df = df[
            descriptions.str.contains(search_text(filters.description), regex=False)
        ]
    return df


def get_wallet(filters: BankFilters) -> Optional[pd.DataFrame]:
    records, _ = get_bank_records(
        start_date=filters.start_date,
        end_date=filters.end_date,
        source_bank=filters.bank,
        page=None,
    )
    return categorize_transactions(records) if records else None


def get_bank_transactions(
    filters: BankFilters = BankFilters(), order="asc", page=1, page_size=50
):
    use_sql_pagination = not (
        filters.category or filters.subcategory or filters.description
    )

    records, total_count = get_bank_records(
        start_date=filters.start_date,
        end_date=filters.end_date,
        source_bank=filters.bank,
        order=order,
        page=page if use_sql_pagination else None,
        page_size=page_size if use_sql_pagination else None,
    )

    if not records:
        return None

    df = categorize_transactions(records)

    if not use_sql_pagination:
        df = filter_transactions(df, filters)
        total_count = len(df)
        start_idx = (page - 1) * page_size
        df = df.iloc[start_idx : start_idx + page_size]

    if df.empty:
        return None

    df = df.assign(name=df["description"].map(suggest_word))
    total_pages = (total_count + page_size - 1) // page_size

    return {
        "transactions": df.to_dict(orient="records"),
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_count": total_count,
            "total_pages": total_pages,
        },
        "meta": {
            "start_date": filters.start_date,
            "end_date": filters.end_date,
        },
    }


def get_distinct_banks():
    return {"banks": get_all_banks()}


def net_amounts(df: pd.DataFrame, groups: List[str]) -> pd.Series:
    df = df[df["category"] != OWN_TRANSFERS]
    payees = df["description"].map(suggest_word).str.casefold()
    is_uncategorized = df["category"] == UNCATEGORIZED

    return (
        df.assign(payee=payees.where(is_uncategorized, ""))
        .groupby([*groups, "payee"])["amount"]
        .sum()
        .round(2)
    )


def spending_groups(filters: BankFilters) -> List[str]:
    return ["category", "subcategory"] if filters.category else ["category"]


def get_outdated_accounts(filters: BankFilters) -> List[ImportCoverage]:
    accounts = get_bank_coverage()
    end_date = max(account.last_date for account in accounts)
    if filters.end_date:
        end_date = min(end_date, date.fromisoformat(filters.end_date))

    return [
        account
        for account in accounts
        if account.source == (filters.bank or account.source)
        and end_date - account.last_date > timedelta(days=OUTDATED_AFTER_DAYS)
    ]


def compute_cash_flow(
    df: pd.DataFrame,
    wallet: pd.DataFrame,
    groups: List[str],
    balance: str,
    aggregate_days: int,
) -> List[CashFlowPoint]:
    frequency = CASH_FLOW_PERIODS.get(aggregate_days, "D")
    wallet_periods = pd.to_datetime(wallet["date"]).dt.to_period(frequency)
    periods = pd.period_range(
        wallet_periods.min(), wallet_periods.max(), freq=frequency
    )

    df = df.assign(period=pd.to_datetime(df["date"]).dt.to_period(frequency))
    net = net_amounts(df, ["period", *groups])
    inflows, outflows = (
        amounts.groupby("period").sum().reindex(periods, fill_value=0)
        for amounts in (net.clip(lower=0), -net.clip(upper=0))
    )
    balances = wallet.groupby(wallet_periods)[balance].last().reindex(periods).ffill()

    return [
        CashFlowPoint(
            date=period.start_time.date(),
            inflow=round(inflow, 2),
            outflow=round(outflow, 2),
            balance=None if pd.isna(period_balance) else period_balance,
        )
        for period, inflow, outflow, period_balance in zip(
            periods, inflows, outflows, balances
        )
    ]


def get_full_summary(
    filters: BankFilters = BankFilters(), aggregate_days: Optional[int] = None
) -> Optional[SummaryResponse]:
    wallet = get_wallet(filters)
    if wallet is None:
        return None

    df = filter_transactions(wallet, filters)
    if df.empty:
        return None

    groups = spending_groups(filters)
    net = net_amounts(df, groups)
    total_income, total_spent = net.clip(lower=0).sum(), -net.clip(upper=0).sum()
    own_transfers = df.loc[df["category"] == OWN_TRANSFERS, "amount"].sum()

    balance = "balance" if filters.bank else "unified_balance"
    chart_data = compute_cash_flow(
        df,
        wallet,
        groups,
        balance,
        aggregate_days or DEFAULT_SUMMARY_AGGREGATION_DAYS,
    )

    return SummaryResponse(
        summary=SummaryTotals(
            total_income=round(total_income, 2),
            total_spent=round(total_spent, 2),
            net_savings=round(total_income - total_spent, 2),
            own_transfers=round(own_transfers, 2),
            balance=chart_data[-1].balance,
            outdated=get_outdated_accounts(filters),
        ),
        chart_data=chart_data,
    )


def compute_categories_pie(
    filters: BankFilters = BankFilters(),
) -> Optional[CategoriesPieResponse]:
    wallet = get_wallet(filters)
    if wallet is None:
        return None

    df = filter_transactions(wallet, filters)
    if df.empty:
        return None

    groups = spending_groups(filters)
    spent = -net_amounts(df, groups).clip(upper=0).groupby(groups).sum()
    spent = spent[spent > 0].sort_values(ascending=False).reset_index()
    total = spent["amount"].sum()

    return CategoriesPieResponse(
        categories=[
            CategoryBreakdown(
                category=row["category"],
                subcategory=row.get("subcategory") or None,
                value=row["amount"],
                percentage=round(row["amount"] / total * 100, 2),
            )
            for row in spent.to_dict(orient="records")
        ],
        total_spent=round(total, 2),
    )


def is_monthly(days_between: pd.Series) -> bool:
    if not 25 <= days_between.median() <= 35:
        return False

    months = (days_between / AVERAGE_DAYS_PER_MONTH).round()
    drift = (days_between - months * AVERAGE_DAYS_PER_MONTH).abs()
    on_schedule = (months >= 1) & (drift <= MAX_PAYMENT_DRIFT_DAYS)
    return bool(on_schedule.mean() >= MIN_MONTHLY_SHARE)


def is_similar_price(amount, other):
    return abs(amount - other) <= MAX_PRICE_DIFFERENCE * abs(other)


def plain_text(text: pd.Series) -> pd.Series:
    return (
        text.astype(str)
        .str.lower()
        .str.replace(r"[^a-z0-9 ]", "", regex=True)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )


def add_payment_names(df: pd.DataFrame) -> pd.DataFrame:
    payees = df["description"].str.split(" | ", regex=False).str[0]
    shops = payees.str.replace(r"\S*\d\S*", "", regex=True)
    is_card_payment = df["type"].str.startswith(INGRO_CARD_PAYMENT, na=False)

    return df.assign(
        name=plain_text(df["description"].mask(is_card_payment, shops)),
        payee=plain_text(payees.mask(is_card_payment, shops)),
    )


def group_similar_payments(df: pd.DataFrame, sim_threshold: int) -> List[List[str]]:
    averages = df.groupby("name", sort=False)["amount"].mean().to_dict()
    payees = df.groupby("name", sort=False)["payee"].first().to_dict()
    names = list(averages)
    groups = []

    while names:
        first, *others = names
        group = [first] + [
            name
            for name in others
            if is_similar_price(averages[first], averages[name])
            and fuzz.token_set_ratio(payees[first], payees[name]) >= sim_threshold
        ]
        groups.append(group)
        grouped = set(group)
        names = [name for name in names if name not in grouped]

    return groups


def since_price_change(payments: pd.DataFrame) -> pd.DataFrame:
    amounts = payments["amount"]
    changed = ~is_similar_price(amounts, amounts.iloc[-1])
    current = payments[~changed[::-1].cummax()[::-1]]
    varies = amounts.std() < MAX_PRICE_DIFFERENCE * abs(amounts.mean())

    if varies and not changed.iloc[: -len(current)].all():
        return payments

    return current


def at_current_price(payments: pd.DataFrame) -> pd.DataFrame:
    current = since_price_change(payments)
    if len(current) >= MIN_PAYMENTS_AT_PRICE:
        return current

    return since_price_change(payments.iloc[:-1])


def is_subscription(payments: pd.DataFrame, min_occurrences: int) -> bool:
    return len(payments) >= min_occurrences and is_monthly(
        payments["date"].diff().dt.days.dropna()
    )


def continues_at_new_price(
    earlier: pd.DataFrame,
    later: pd.DataFrame,
    min_occurrences: int,
) -> bool:
    days_between = (later["date"].min() - earlier["date"].max()).days
    return (
        0 < days_between <= OUTDATED_AFTER_DAYS
        and (earlier["amount"].mean() > 0) == (later["amount"].mean() > 0)
        and is_subscription(pd.concat([earlier, later]), min_occurrences)
    )


def join_price_changes(
    groups: List[pd.DataFrame], min_occurrences: int, sim_threshold: int
) -> List[pd.DataFrame]:
    subscriptions, payees, others = [], [], []

    for later in sorted(groups, key=lambda payments: payments["date"].min()):
        payee = later["payee"].iloc[0]
        for index, earlier in enumerate(subscriptions):
            if fuzz.token_set_ratio(payees[index], payee) < sim_threshold:
                continue
            if continues_at_new_price(earlier, later, min_occurrences):
                subscriptions[index] = pd.concat([earlier, later])
                payees[index] = later["payee"].iloc[-1]
                break
        else:
            if is_subscription(later, min_occurrences):
                subscriptions.append(later)
                payees.append(later["payee"].iloc[-1])
            else:
                others.append(later)

    return subscriptions + others


def compute_recurring_transactions(
    filters: BankFilters = BankFilters(),
    min_occurrences=MIN_RECURRING_PAYMENTS,
    sim_threshold=80,
):
    history = get_wallet(replace(filters, start_date=None))
    if history is None:
        return RecurringResponse(recurring=[])

    history["date"] = pd.to_datetime(history["date"])
    active_cutoff = max(
        history["date"].max() - timedelta(days=OUTDATED_AFTER_DAYS),
        pd.Timestamp(filters.start_date or 0),
    )

    df = filter_transactions(history, filters)
    df = add_payment_names(df)
    df = df[(df["name"] != "") & (df["category"] != OWN_TRANSFERS)]

    group_numbers = {
        name: number
        for number, group in enumerate(group_similar_payments(df, sim_threshold))
        for name in group
    }
    by_group = df.sort_values("date", kind="stable").groupby(df["name"].map(group_numbers))
    groups = [payments for _, payments in by_group]
    recurring = []

    for payments in join_price_changes(groups, min_occurrences, sim_threshold):
        if len(payments) < min_occurrences or payments["date"].max() < active_cutoff:
            continue

        sub = at_current_price(payments)
        amount_mean = sub["amount"].mean()
        if len(sub) < MIN_PAYMENTS_AT_PRICE or amount_mean == 0:
            continue

        if not any(is_subscription(p, min_occurrences) for p in (payments, sub)):
            continue

        occurrences = [
            RecurringTransactionPoint(
                date=row["date"].date(),
                amount=row["amount"],
                description=row["description"],
            )
            for _, row in sub.iterrows()
        ]

        tx_start_date = sub["date"].min().date()
        tx_end_date = sub["date"].max().date()
        category = sub["category"].iloc[0] if "category" in sub.columns else "Other"

        description = sub["description"].iloc[-1]
        tx = RecurringTransaction(
            name=suggest_word(description),
            description=description,
            avg_amount=round(amount_mean, 2),
            occurrences=occurrences,
            frequency="Monthly",
            category=category,
            start_date=tx_start_date,
            end_date=tx_end_date,
        )
        recurring.append(tx)

    recurring = sorted(
        recurring,
        key=lambda r: abs(r.avg_amount) * len(r.occurrences),
        reverse=True,
    )

    if not recurring:
        return RecurringResponse(recurring=[])

    by_category = defaultdict(list)
    for tx in recurring:
        by_category[tx.category or "Other"].append(tx)

    grouped = [
        RecurringCategoryGroup(category=cat, transactions=txs)
        for cat, txs in by_category.items()
    ]

    return RecurringResponse(recurring=grouped)
