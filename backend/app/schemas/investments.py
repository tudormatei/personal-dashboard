from typing import List, Literal, Optional
from uuid import UUID
from pydantic import BaseModel, Field
from datetime import date

from ..constants.investments import MAX_PROJECTION_DAYS, MAX_SIMULATIONS

Broker = Literal["ibkr", "xtb"]


class XtbUploadResponse(BaseModel):
    imported: int
    duplicates: int


class AccountInfo(BaseModel):
    currency: str
    type: str
    id: str


class CashReport(BaseModel):
    starting: float
    ending: float
    deposits: float
    withdrawals: float


class ValueOverTimePoint(BaseModel):
    date: date
    cash: float
    total: float


class StatementFund(BaseModel):
    amount: float
    symbol: str
    date: date
    activityCode: str
    activityDescription: str


class OpenPosition(BaseModel):
    currency: str
    symbol: str
    description: str
    position: float
    markPrice: float
    positionValue: float
    costBasisPrice: float
    costBasisMoney: float
    percentOfNAV: float
    fxRateToBase: float


class Trade(BaseModel):
    date: date
    quantity: float
    tradePrice: float
    ibCommission: float | None
    buySell: str
    netCash: float
    symbol: str


class CashTransaction(BaseModel):
    date: date
    amount: float
    type: str
    fxRateToBase: float | None


class TimeWeightedReturnItem(BaseModel):
    date: str
    twr: float


class TimeWeightedReturn(BaseModel):
    total: float
    series: List[TimeWeightedReturnItem]


class PortfolioSummary(BaseModel):
    profitLoss: float
    value: float
    returnPercent: float | None
    cash: float
    growthPercent: float
    valueGrowth: float
    deposits: float
    withdrawals: float


class FinancialReport(BaseModel):
    reports: int
    fromDate: date
    toDate: date
    account: AccountInfo
    cashReport: CashReport
    valueOverTime: List[ValueOverTimePoint]
    statementFunds: List[StatementFund]
    openPositions: List[OpenPosition]
    trades: List[Trade]
    cashTransactions: List[CashTransaction]
    timeWeightedReturn: TimeWeightedReturn
    summary: PortfolioSummary


class BrokerSummary(BaseModel):
    broker: Broker
    share: float
    summary: PortfolioSummary


class OverviewPoint(BaseModel):
    date: date
    total: float
    ibkr: float | None = None
    xtb: float | None = None


class AllocationItem(BaseModel):
    name: str
    amount: float
    share: float


class InvestmentsOverview(BaseModel):
    currency: str
    fromDate: date
    toDate: date
    summary: PortfolioSummary
    brokers: List[BrokerSummary]
    allocation: List[AllocationItem]
    valueOverTime: List[OverviewPoint]
    timeWeightedReturn: TimeWeightedReturn


class MonteCarloRequest(BaseModel):
    start_value: float = Field(gt=0)
    twr_series: List[TimeWeightedReturnItem] = Field(min_length=2)
    monthly_deposit: float = Field(default=200, ge=0)
    monthly_withdrawal: float = Field(default=0, ge=0)
    days_ahead: int = Field(default=100, ge=1, le=MAX_PROJECTION_DAYS)
    sims: int = Field(default=5000, ge=1, le=MAX_SIMULATIONS)
    target_value: float | None = Field(default=None, gt=0)


class PortfolioProjectionPoint(BaseModel):
    date: date
    p5: float
    p25: float
    p50: float
    p75: float
    p95: float
    baseline: float


class GoalAchievement(BaseModel):
    targetValue: float
    successProbability: float


class MonteCarloResult(BaseModel):
    portfolioProjection: List[PortfolioProjectionPoint]
    goalAchievement: GoalAchievement | None


class MonteCarloResponse(BaseModel):
    job_id: UUID
    status: Literal["running", "finished", "failed"]
    result: Optional[MonteCarloResult] = None
