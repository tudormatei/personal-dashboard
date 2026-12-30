import asyncio
from collections import defaultdict
from datetime import timedelta
import io
from typing import List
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
    CategoriesPieResponse,
    CategoryBreakdown,
    CategoryTrend,
    RecurringCategoryGroup,
    RecurringResponse,
    RecurringTransaction,
    RecurringTransactionPoint,
    TopCategoriesResponse,
    TrendPeriod,
    WeeklySpending,
)

from ..repositories.bank import (
    fetch_bank_coverage,
    get_all_banks,
    get_bank_records,
    insert_bank_records,
    update_transaction_order,
    update_unified_balances,
)
from ..repositories.categories import fetch_ignored_phrases

from ..constants.health import AVERAGE_DAYS_PER_MONTH
from ..constants.bank import (
    DEFAULT_SUMMARY_AGGREGATION_DAYS,
    INGRO_DETAILS,
    INGRO_HEADER,
    INGRO_PAYEE,
    MAX_PAYMENT_DRIFT_DAYS,
    MIN_RECURRING_PAYMENTS,
    NUMBER_INGNL_COLUMNS,
    NUMBER_INGRO_COLUMNS,
    NUMBER_REVOLUT_COLUMNS,
    REVOLUT_BANKS,
    REVOLUT_MAIN_PRODUCT,
    STATEMENT_TIME_FORMATS,
    STORED_CURRENCY,
    Bank,
)
from .categories import categorize_transactions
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


def save_statement(statement: pd.DataFrame) -> int:
    if statement.empty:
        return 0

    source_bank = statement["SourceBank"].iloc[0]
    stored, _ = get_bank_records(source_bank=source_bank, page=None)
    inserted_rows = insert_bank_records(statement)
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

    for record in records:
        bank = record["source_bank"]
        if bank not in latest_balance and record["balance"] is not None:
            latest_balance[bank] = record["balance"] - (record["amount"] or 0)

    updates = []
    for record in records:
        if record["balance"] is not None:
            latest_balance[record["source_bank"]] = record["balance"]
        updates.append((round(sum(latest_balance.values()), 2), record["id"]))

    update_unified_balances(updates)


def filter_bank_records(df):
    descriptions = df["Description"].fillna("").astype(str)

    condition = df["Type"].str.lower() != "exchange"

    for phrase in fetch_ignored_phrases():
        matches_phrase = pd.Series(True, index=df.index)
        for word in phrase.split():
            matches_phrase &= descriptions.str.contains(
                rf"\b{re.escape(word)}(?:\W|$)", case=False
            )
        condition &= ~matches_phrase

    return df[condition]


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


def get_bank_transactions(
    start_date=None,
    end_date=None,
    bank=None,
    description=None,
    order="asc",
    category=None,
    subcategory=None,
    page=1,
    page_size=50,
):
    use_sql_pagination = not category and not subcategory

    records, total_count = get_bank_records(
        start_date=start_date,
        end_date=end_date,
        source_bank=bank,
        description=description,
        order=order,
        page=page if use_sql_pagination else None,
        page_size=page_size if use_sql_pagination else None,
    )

    if not records:
        return None

    df = categorize_transactions(records)

    if category:
        df = df[df["category"].str.lower() == category.lower()]
    if subcategory:
        df = df[df["subcategory"].str.lower() == subcategory.lower()]

    if not use_sql_pagination:
        total_count = len(df)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        df = df.iloc[start_idx:end_idx]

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
            "start_date": start_date,
            "end_date": end_date,
        },
    }


def get_distinct_banks():
    return {"banks": get_all_banks()}


def compute_summary(transactions):
    total_income = 0
    total_spent = 0

    for tx in transactions:
        amount = tx.get("amount") or 0
        if amount >= 0:
            total_income += amount
        else:
            total_spent += abs(amount)

    return {
        "total_income": total_income,
        "total_spent": total_spent,
        "net_savings": total_income - total_spent,
    }


def compute_daily_flows(transactions_df: pd.DataFrame, aggregate_days):
    transactions_df["date"] = pd.to_datetime(transactions_df["date"])

    transactions_df["inflow"] = transactions_df["amount"].apply(
        lambda x: x if x > 0 else 0
    )
    transactions_df["outflow"] = transactions_df["amount"].apply(
        lambda x: abs(x) if x < 0 else 0
    )

    if aggregate_days == 7:
        transactions_df["period"] = (
            transactions_df["date"]
            .dt.to_period("W")
            .apply(lambda p: p.start_time.date())
        )
    elif aggregate_days == 30:
        transactions_df["period"] = (
            transactions_df["date"]
            .dt.to_period("M")
            .apply(lambda p: p.start_time.date())
        )
    else:
        transactions_df["period"] = transactions_df["date"].dt.date

    summary = (
        transactions_df.sort_values("date", kind="stable")
        .groupby("period", as_index=False)
        .agg(
            inflow=("inflow", "sum"),
            outflow=("outflow", "sum"),
            unified_balance=("unified_balance", "last"),
        )
        .rename(columns={"period": "date"})
        .sort_values("date")
    )

    return [
        {
            "date": row["date"],
            "inflow": float(row["inflow"]),
            "outflow": float(row["outflow"]),
            "unified_balance": (
                float(row["unified_balance"])
                if row["unified_balance"] is not None
                else None
            ),
        }
        for _, row in summary.iterrows()
    ]


def get_full_summary(aggregate_days, start_date=None, end_date=None):
    records, _ = get_bank_records(
        start_date=start_date,
        end_date=end_date,
        page=None,
        page_size=None,
    )
    if not records:
        return None

    transactions_df = categorize_transactions(records)
    summary = compute_summary(records)
    chart_data = compute_daily_flows(
        transactions_df,
        aggregate_days if aggregate_days else DEFAULT_SUMMARY_AGGREGATION_DAYS,
    )

    return {
        "summary": summary,
        "chart_data": chart_data,
    }


def compute_categories_pie(start_date, end_date, bank):
    records, _ = get_bank_records(
        start_date=start_date,
        end_date=end_date,
        source_bank=bank,
        page=None,
        page_size=None,
    )
    if not records:
        return None

    df = categorize_transactions(records)
    df = df[df["amount"] < 0].copy()
    df["value"] = df["amount"].abs()

    grouped = df.groupby(["category"], as_index=False)["value"].sum()
    total = grouped["value"].sum()

    grouped["value"] = grouped["value"].round(2)
    grouped["percentage"] = ((grouped["value"] / total) * 100).round(2)

    categories = [
        CategoryBreakdown(
            category=row["category"],
            subcategory=None,
            value=float(row["value"]),
            percentage=float(row["percentage"]),
        )
        for _, row in grouped.iterrows()
    ]

    return CategoriesPieResponse(
        categories=categories, total_spent=float(total.round(2))
    )


def compute_top_categories(start_date, end_date, bank):
    records, _ = get_bank_records(
        end_date=end_date,
        source_bank=bank,
        page=None,
        page_size=None,
    )
    if not records:
        return None

    start = pd.Timestamp(start_date) if start_date else None

    df = categorize_transactions(records)
    df["date"] = pd.to_datetime(df["date"])
    if start and df["date"].max() < start:
        return None

    df["month"] = df["date"].dt.to_period("M")
    df["abs_amount"] = df["amount"].apply(lambda x: abs(x) if x < 0 else 0)

    latest = df["month"].max()
    prev = latest - 1
    first_day = start.day if start and start.to_period("M") == latest else 1
    last_day = df["date"].max().day

    same_days = df[df["date"].dt.day.between(first_day, last_day)]
    monthly = same_days.groupby(["month", "category"], as_index=False)[
        "abs_amount"
    ].sum()
    latest_df = monthly[(monthly["month"] == latest) & (monthly["abs_amount"] > 0)]
    prev_df = monthly[monthly["month"] == prev]

    merged = pd.merge(
        latest_df, prev_df, on="category", how="left", suffixes=("_current", "_prev")
    )

    amount_cols = ["abs_amount_current", "abs_amount_prev"]
    merged[amount_cols] = merged[amount_cols].fillna(0).round(2)

    merged["percent_change"] = (
        (merged["abs_amount_current"] - merged["abs_amount_prev"])
        / merged["abs_amount_prev"].replace(0, 1)
        * 100
    ).round(1)

    top5 = merged.nlargest(5, "abs_amount_current")

    latest_month_df = same_days[same_days["month"] == latest].copy()
    latest_month_df["week_start"] = (
        latest_month_df["date"].dt.to_period("W").apply(lambda r: r.start_time)
    )

    weekly = (
        latest_month_df.groupby(["category", "week_start"], as_index=False)[
            "abs_amount"
        ]
        .sum()
        .sort_values(["category", "week_start"])
    )

    top_categories = []
    for _, row in top5.iterrows():
        cat = row["category"]
        weekly_cat = weekly[weekly["category"] == cat]

        weekly_distribution = [
            WeeklySpending(
                week_start=w["week_start"].strftime("%Y-%m-%d"),
                amount=float(w["abs_amount"]),
            )
            for _, w in weekly_cat.iterrows()
        ]

        top_categories.append(
            CategoryTrend(
                category=cat,
                amount_current=float(row["abs_amount_current"]),
                amount_prev=float(row["abs_amount_prev"]),
                percent_change=(
                    float(row["percent_change"])
                    if row["abs_amount_prev"] != 0
                    else None
                ),
                weekly_distribution=weekly_distribution,
            )
        )

    return TopCategoriesResponse(
        period=TrendPeriod(current=str(latest), previous=str(prev)),
        top_categories=top_categories,
    )


def is_monthly(days_between: pd.Series) -> bool:
    if not 25 <= days_between.median() <= 35:
        return False

    months = (days_between / AVERAGE_DAYS_PER_MONTH).round()
    drift = (days_between - months * AVERAGE_DAYS_PER_MONTH).abs()
    return bool((months >= 1).all() and (drift <= MAX_PAYMENT_DRIFT_DAYS).all())


def compute_recurring_transactions(
    start_date=None,
    end_date=None,
    bank=None,
    min_occurrences=MIN_RECURRING_PAYMENTS,
    eps=0.3,
    sim_threshold=80,
):
    records, _ = get_bank_records(
        start_date=start_date,
        end_date=end_date,
        source_bank=bank,
        page=None,
        page_size=None,
    )

    if not records:
        return RecurringResponse(recurring=[])

    df = categorize_transactions(records)

    if df.empty:
        return RecurringResponse(recurring=[])

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df["description_norm"] = (
        df["description"]
        .astype(str)
        .str.lower()
        .str.replace(r"[^a-z0-9 ]", "", regex=True)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )

    df = df.dropna(subset=["date", "amount"])
    df = df[df["description_norm"] != ""].copy()

    if df.empty:
        return RecurringResponse(recurring=[])

    descriptions = df["description_norm"].unique().tolist()

    clusters = []
    used = set()

    for desc in descriptions:
        if desc in used:
            continue

        group = [desc]
        used.add(desc)

        for other in descriptions:
            if other in used:
                continue

            sim = fuzz.token_set_ratio(desc, other)
            if sim >= sim_threshold:
                mean_a = df.loc[df["description_norm"] == desc, "amount"].mean()
                mean_b = df.loc[df["description_norm"] == other, "amount"].mean()

                if np.isclose(mean_a, mean_b, rtol=0.3):
                    group.append(other)
                    used.add(other)

        clusters.append(group)

    recurring = []
    active_cutoff = df["date"].max() - timedelta(days=35)

    for group in clusters:
        sub = df[df["description_norm"].isin(group)].copy()

        if len(sub) < min_occurrences:
            continue

        sub = sub.sort_values("date")
        deltas = sub["date"].diff().dt.days.dropna()

        if deltas.empty:
            continue

        amount_std = sub["amount"].std()
        amount_mean = sub["amount"].mean()

        if pd.isna(amount_std):
            amount_std = 0

        if amount_mean == 0:
            continue

        amount_ratio = amount_std / abs(amount_mean)

        if amount_ratio >= eps:
            continue

        if not is_monthly(deltas):
            continue

        last_payment_date = sub["date"].max()
        if last_payment_date < active_cutoff:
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

        tx = RecurringTransaction(
            description=sub["description"].iloc[0],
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
