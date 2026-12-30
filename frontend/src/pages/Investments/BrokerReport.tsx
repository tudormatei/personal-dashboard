import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import Alert from "../../components/Alert/Alert";
import ChartTooltip, {
  type TooltipRow,
} from "../../components/ChartTooltip/ChartTooltip";
import type { Slice } from "../../components/DonutChart/DonutChart";
import { Section, SplitGrid } from "../../components/Layout/Layout";
import Loader from "../../components/Loader/Loader";
import PhoneList from "../../components/PhoneList/PhoneList";
import Table from "../../components/Table/Table";
import { SubHeader } from "../../components/Typography/Headings";
import { chartStyles, colors } from "../../constants/styling";
import { useChartStyles } from "../../hooks/useChartStyles";
import { useIsPhone } from "../../hooks/useIsPhone";
import type { components } from "../../types/api-routes";
import type { DateRange } from "../../types/types";
import {
  formatDate,
  formatMoney,
  formatNumber,
} from "../../utils/utils";
import AllocationChart from "./AllocationChart";
import GrowthChart from "./GrowthChart";
import MonteCarloSimulation from "./MonteCarloSimulation";
import SummaryCards from "./SummaryCards";
import { useInvestments } from "./useInvestments";
import ValueChart from "./ValueChart";

type ActivityAccumulator = Record<
  string,
  {
    activityCode: string;
    activityDescription: string;
    total: number;
    count: number;
  }
>;

type DailyAccumulator = Record<
  string,
  {
    date: string;
    inflow: number;
    outflow: number;
    activitiesMap: ActivityAccumulator;
  }
>;

type ActivitySummary = {
  activityCode: string;
  activityDescription: string;
  total: number;
  count: number;
};

type DailyFundSummary = {
  date: string;
  inflow: number;
  outflow: number;
  activities: ActivitySummary[];
};

type FinancialReport = components["schemas"]["FinancialReport"];

type BrokerReportProps = {
  broker: components["schemas"]["BrokerSummary"]["broker"];
  range: DateRange;
};

const LINES = [
  { key: "total", name: "Total Value", color: colors.charts.primary },
  { key: "cash", name: "Cash", color: colors.charts.secondary },
];

const MAX_ACTIVITIES = 5;
const MIN_CASH_FLOW = 10;

const getActivityRows = (
  activities: ActivitySummary[],
  currency: string,
): TooltipRow[] => {
  const rows: TooltipRow[] = activities
    .slice(0, MAX_ACTIVITIES)
    .map(({ activityDescription, total, count }) => ({
      name: count > 1 ? `${activityDescription} (${count})` : activityDescription,
      value: formatMoney(total, currency),
      color: total < 0 ? colors.charts.loss : colors.charts.profit,
    }));
  const hidden = activities.length - MAX_ACTIVITIES;

  return hidden > 0 ? [...rows, { name: `+${hidden} more` }] : rows;
};

const getHoldings = (
  positions: FinancialReport["openPositions"],
  baseCurrency: string,
): Slice[] => {
  const symbols = positions.map(({ symbol }) => symbol);

  return positions.map(
    ({ symbol, currency, positionValue, fxRateToBase, percentOfNAV }) => ({
      name:
        symbols.indexOf(symbol) === symbols.lastIndexOf(symbol)
          ? symbol
          : `${symbol} (${currency})`,
      amount: positionValue * fxRateToBase,
      share: percentOfNAV,
      original:
        currency === baseCurrency
          ? undefined
          : { amount: positionValue, currency },
    }),
  );
};

const BrokerReport = ({ broker, range }: BrokerReportProps) => {
  const isPhone = useIsPhone();
  const chart = useChartStyles();
  const { data, loading, alert } = useInvestments<FinancialReport>(
    `?broker=${broker}`,
    range,
  );

  const fundsData: DailyFundSummary[] = data?.statementFunds
    ? Object.values(
        data.statementFunds.reduce<DailyAccumulator>((acc, fund) => {
          const amountInBase = fund.amount;

          if (Math.abs(amountInBase) < MIN_CASH_FLOW) return acc;

          if (!acc[fund.date]) {
            acc[fund.date] = {
              date: fund.date,
              inflow: 0,
              outflow: 0,
              activitiesMap: {},
            };
          }

          if (amountInBase >= 0) {
            acc[fund.date].inflow += amountInBase;
          } else {
            acc[fund.date].outflow += Math.abs(amountInBase);
          }

          const activityKey = `${fund.activityCode}__${fund.activityDescription}`;

          if (!acc[fund.date].activitiesMap[activityKey]) {
            acc[fund.date].activitiesMap[activityKey] = {
              activityCode: fund.activityCode,
              activityDescription: fund.activityDescription,
              total: 0,
              count: 0,
            };
          }

          acc[fund.date].activitiesMap[activityKey].total += amountInBase;
          acc[fund.date].activitiesMap[activityKey].count += 1;

          return acc;
        }, {}),
      ).map(({ activitiesMap, ...day }) => ({
        ...day,
        activities: Object.values(activitiesMap).sort(
          (a, b) => Math.abs(b.total) - Math.abs(a.total),
        ),
      }))
    : [];

  const hasFxRates = !!data?.cashTransactions.some(
    (transaction) => transaction.fxRateToBase !== null,
  );
  const hasCommissions = !!data?.trades.some(
    (trade) => trade.ibCommission !== null,
  );
  const sortedTrades = [...(data?.trades ?? [])].sort((a, b) =>
    b.date.localeCompare(a.date),
  );
  const cashTransactions = [...(data?.cashTransactions ?? [])].sort((a, b) =>
    b.date.localeCompare(a.date),
  );

  const currency = data?.account.currency ?? "";

  if (loading) return <Loader text="Loading investment data..." />;
  if (alert) return <Alert {...alert} />;
  if (!data) return null;

  return (
    <>
      <SummaryCards
        summary={data.summary}
        currency={currency}
        fromDate={data.fromDate}
        toDate={data.toDate}
      />

      <SplitGrid columns={data.openPositions.length > 0 ? "2fr 1fr" : "1fr"}>
        <Section>
          <SubHeader>Open Positions</SubHeader>
          {isPhone ? (
            <PhoneList
              empty="No open positions found for this period"
              items={data.openPositions.map((pos) => {
                const pl = pos.positionValue - pos.costBasisMoney;
                return {
                  key: `${pos.symbol}-${pos.currency}`,
                  title: pos.symbol,
                  subtitle: `${pos.percentOfNAV}% of NAV`,
                  value: formatMoney(pos.positionValue, pos.currency),
                  note: (
                    <span
                      style={{
                        color:
                          pl >= 0
                            ? colors.charts.profit
                            : colors.charts.loss,
                      }}
                    >
                      {formatMoney(pl, pos.currency)}
                    </span>
                  ),
                  details: [
                    ["Description", pos.description],
                    ["Quantity", formatNumber(pos.position, 4)],
                    ["Mark Price", formatMoney(pos.markPrice, pos.currency)],
                    ["Cost Basis", formatMoney(pos.costBasisMoney, pos.currency)],
                    ["P/L", formatMoney(pl, pos.currency)],
                  ],
                };
              })}
            />
          ) : (
            <Table
              empty="No open positions found for this period"
              headers={[
                "Symbol",
                { label: "Description", className: "truncate" },
                "Currency",
                { label: "Quantity", className: "number wider" },
                { label: "Mark Price", className: "number wider" },
                { label: "Value", className: "number" },
                { label: "Cost Basis", className: "number wider" },
                { label: "P/L", className: "number" },
                { label: "% of NAV", className: "number" },
              ]}
            >
              {data.openPositions.map((pos, i) => {
                const pl = pos.positionValue - pos.costBasisMoney;
                return (
                  <tr key={i}>
                    <td>{pos.symbol}</td>
                    <td className="truncate" title={pos.description}>
                      {pos.description}
                    </td>
                    <td>{pos.currency}</td>
                    <td className="number wider">
                      {formatNumber(pos.position, 4)}
                    </td>
                    <td className="number wider">
                      {formatMoney(pos.markPrice)}
                    </td>
                    <td className="number">
                      {formatMoney(pos.positionValue)}
                    </td>
                    <td className="number wider">
                      {formatMoney(pos.costBasisMoney)}
                    </td>
                    <td
                      className="number"
                      style={{
                        color:
                          pl >= 0 ? colors.charts.profit : colors.charts.loss,
                      }}
                    >
                      {formatMoney(pl)}
                    </td>
                    <td className="number">{pos.percentOfNAV}%</td>
                  </tr>
                );
              })}
            </Table>
          )}
        </Section>

        {data.openPositions.length > 0 && (
          <AllocationChart
            holdings={getHoldings(data.openPositions, currency)}
            summary={data.summary}
            currency={currency}
          />
        )}
      </SplitGrid>

      <GrowthChart series={data.timeWeightedReturn.series} />
      <ValueChart data={data.valueOverTime} lines={LINES} currency={currency} />

      <MonteCarloSimulation
        startValue={data.summary.value}
        twrSeries={data.timeWeightedReturn.series}
        currency={currency}
      />

      <SplitGrid columns="2fr 3fr">
        <Section>
          <SubHeader>Cash Transactions</SubHeader>
          <Table
            empty="No cash transactions found for this period"
            headers={[
              "Date",
              "Type",
              { label: "Amount", className: "number" },
              ...(hasFxRates
                ? [{ label: "FX Rate", className: "number" }]
                : []),
            ]}
            scrollable
          >
            {cashTransactions.map((t, i) => (
                <tr key={i}>
                  <td>{formatDate(t.date)}</td>
                  <td className="wrap">{t.type}</td>
                  <td
                    className="number"
                    style={{
                      color:
                        t.amount >= 0
                          ? colors.charts.profit
                          : colors.charts.loss,
                    }}
                  >
                    {formatMoney(t.amount)}
                  </td>
                  {hasFxRates && (
                    <td className="number">
                      {formatNumber(t.fxRateToBase, 4)}
                    </td>
                  )}
                </tr>
              ))}
          </Table>
        </Section>

        <Section>
          <SubHeader>Trades</SubHeader>
          {isPhone ? (
            <PhoneList
              empty="No trades found for this period"
              scrollable
              items={sortedTrades.map((trade, i) => ({
                key: i,
                title: trade.symbol,
                subtitle: formatDate(trade.date),
                value: formatMoney(trade.netCash),
                note: (
                  <span
                    style={{
                      color:
                        trade.buySell === "BUY"
                          ? colors.charts.profit
                          : colors.charts.loss,
                    }}
                  >
                    {trade.buySell}
                  </span>
                ),
                details: [
                  ["Quantity", formatNumber(Math.abs(trade.quantity), 4)],
                  ["Trade Price", formatMoney(trade.tradePrice)],
                  ...(hasCommissions
                    ? ([
                        ["Commission", formatMoney(trade.ibCommission)],
                      ] as [string, string][])
                    : []),
                  ["Net Value", formatMoney(trade.netCash)],
                ],
              }))}
            />
          ) : (
            <Table
              empty="No trades found for this period"
              headers={[
                "Date",
                "Side",
                "Symbol",
                { label: "Quantity", className: "number" },
                { label: "Trade Price", className: "number" },
                ...(hasCommissions
                  ? [{ label: "Commission", className: "number" }]
                  : []),
                { label: "Net Value", className: "number" },
              ]}
              scrollable
            >
              {sortedTrades.map((trade, i) => (
                  <tr key={i}>
                    <td>{formatDate(trade.date)}</td>
                    <td
                      style={{
                        color:
                          trade.buySell === "BUY"
                            ? colors.charts.profit
                            : colors.charts.loss,
                      }}
                    >
                      {trade.buySell}
                    </td>
                    <td>{trade.symbol}</td>
                    <td className="number">
                      {formatNumber(Math.abs(trade.quantity), 4)}
                    </td>
                    <td className="number">{formatMoney(trade.tradePrice)}</td>
                    {hasCommissions && (
                      <td className="number">
                        {formatMoney(trade.ibCommission)}
                      </td>
                    )}
                    <td className="number">{formatMoney(trade.netCash)}</td>
                  </tr>
                ))}
            </Table>
          )}
        </Section>
      </SplitGrid>

      <Section>
        <SubHeader>Daily Cash Flows</SubHeader>
        {fundsData.length === 0 ? (
          <Alert
            text={`No cash flows of ${formatMoney(MIN_CASH_FLOW, currency)} or more found for this period`}
            type="info"
          />
        ) : (
          <ResponsiveContainer width="100%" height={chartStyles.height}>
            <BarChart data={fundsData} margin={chart.margin}>
              <CartesianGrid {...chartStyles.grid} />
              <XAxis {...chart.dateAxis(fundsData)} />
              <YAxis {...chart.yAxis(`Value (${currency})`)} />
              <Tooltip
                {...chart.tooltip}
                content={
                  <ChartTooltip
                    formatValue={(value) => formatMoney(value, currency)}
                    formatLabel={formatDate}
                    getExtraRows={({ activities }: DailyFundSummary) =>
                      getActivityRows(activities, currency)
                    }
                  />
                }
              />
              <Legend {...chartStyles.legend} />
              <Bar
                dataKey="inflow"
                fill={colors.charts.profit}
                name="Inflow"
                stackId="flow"
              />
              <Bar
                dataKey="outflow"
                fill={colors.charts.loss}
                name="Outflow"
                stackId="flow"
              />
            </BarChart>
          </ResponsiveContainer>
        )}
      </Section>
    </>
  );
};

export default BrokerReport;
