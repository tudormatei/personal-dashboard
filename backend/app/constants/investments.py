# IBKR Flex Queries
BASE_URL = "https://ndcdyn.interactivebrokers.com/AccountManagement/FlexWebService"
FLEX_VERSION = 3
ACCOUNT_INCEPTION = "2024-09-01"
DATE_FMT = "%Y-%m-%d"
FULL_PRECISION_FIELDS = {
    "@position",
    "@quantity",
    "@markPrice",
    "@tradePrice",
    "@costBasisPrice",
    "@fxRateToBase",
}
FLEX_CACHE_SECONDS = 3600
FLEX_NO_STATEMENT_CODE = "1003"
FLEX_IN_PROGRESS_CODE = "1019"
FLEX_DATETIME_FMT = "%Y%m%d;%H%M%S"
FLEX_CASH_FLOW_TYPE = "Deposits/Withdrawals"
FLEX_CONVERSION_SYMBOL = r"[A-Z]{3}\.[A-Z]{3}"
FLEX_CANCELLED_SUFFIX = "(Ca.)"
FLEX_CANCELLED_TRADE_CODE = "CA"
MAX_FILL_GAP_SECONDS = 120
MAX_FILL_PRICE_GAP = 0.01
PROJECTION_PERCENTILES = [5, 25, 50, 75, 95]
TRADING_DAYS_PER_MONTH = 21
MAX_SIMULATIONS = 100_000
MAX_PROJECTION_DAYS = 2520

TEXT_FIELDS = {"@symbol", "@description", "@activityDescription", "@accountId"}

OVERVIEW_CURRENCY = "EUR"

# XTB
XTB_CASH_SHEET = "Cash Operations"
XTB_POSITIONS_SHEET = "Open Positions"
XTB_SHEETS = {XTB_CASH_SHEET, XTB_POSITIONS_SHEET}
XTB_CASH_COLUMNS = {
    "Type",
    "Instrument",
    "Ticker",
    "Time",
    "Amount",
    "ID",
    "Comment",
}
XTB_TRADE_TYPE = r"purchase|sale"
XTB_TAX_TYPE = r"tax"
XTB_CASH_FLOW_TYPE = r"deposit|withdrawal|transfer"
XTB_TRADE_COMMENT = r"(OPEN|CLOSE) BUY (?:\S+ )?([\d.]+)(?:/[\d.]+)? @ ([\d.]+)"
SHARE_DECIMALS = 8

# European Central Bank rates
RATES_URL = "https://api.frankfurter.dev/v1"

# Yahoo Finance
PRICES_URL = "https://query1.finance.yahoo.com/v8/finance/chart"
PRICES_USER_AGENT = "Mozilla/5.0"
PRICES_TIMEOUT_SECONDS = 20
PRICES_MARGIN_DAYS = 10
YAHOO_SUFFIXES = {
    "BE": ".BR",
    "CH": ".SW",
    "CZ": ".PR",
    "DE": ".DE",
    "DK": ".CO",
    "ES": ".MC",
    "FI": ".HE",
    "FR": ".PA",
    "IT": ".MI",
    "NL": ".AS",
    "NO": ".OL",
    "PL": ".WA",
    "PT": ".LS",
    "RO": ".RO",
    "SE": ".ST",
    "UK": ".L",
    "US": "",
}
