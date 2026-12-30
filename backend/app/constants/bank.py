from enum import Enum

NUMBER_REVOLUT_COLUMNS = 10
NUMBER_INGRO_COLUMNS = 5
NUMBER_INGNL_COLUMNS = 11

INGRO_HEADER = ["Data", "Detalii tranzactie", "Debit", "Credit", "Balanta"]
INGRO_DETAILS = r"(.+?)(Data(?: finalizarii[^:]*)?:.*)"
INGRO_CARD_PAYMENT = "Cumparare POS"
INGRO_PAYEE = r"(?:Tranzactie la|Ordonator|Beneficiar):\s*([^\n]+)"

STORED_CURRENCY = "EUR"

UNCATEGORIZED = "Other"
OWN_TRANSFERS = "Own Transfers"
TRANSFERS = ("Transfers", "People")

TRANSFER_PREFIX = r"^(?:transfer (?:to|from)|payment from)\s+"
COUNTRY_AND_CITY = r"\s[A-Z]{2}(?=\s|$).*"
REFERENCE_CODE = r"\s-\s|(?:\s+|\*)\S*\d"
TRAILING_MONTH = (
    r"\s+for\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*$"
)
EXCHANGE_TYPE = "exchange"
TRANSFER_TYPES = ("transfer", "incasare")

MAX_WORD_EXAMPLES = 50

DEFAULT_SUMMARY_AGGREGATION_DAYS = 7
CASH_FLOW_PERIODS = {7: "W", 30: "M"}


class Bank(Enum):
    ING_RON = "ing_ron"
    ING_EUR = "ing_eur"
    REV_RON = "rev_ron"
    REV_EUR = "rev_eur"


REVOLUT_BANKS = {"EUR": Bank.REV_EUR, "RON": Bank.REV_RON}
REVOLUT_MAIN_PRODUCT = "CURRENT"

STATEMENT_TIME_FORMATS = ["", " %H:%M", " %H:%M:%S", " %I:%M %p", " %I:%M:%S %p"]

OUTDATED_AFTER_DAYS = 35

MIN_RECURRING_PAYMENTS = 3
MIN_PAYMENTS_AT_PRICE = 2
MIN_MONTHLY_SHARE = 0.75
MAX_PAYMENT_DRIFT_DAYS = 7
MAX_PRICE_DIFFERENCE = 0.3
