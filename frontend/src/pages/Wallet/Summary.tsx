import { useState } from "react";
import { SubHeader } from "../../components/Typography/Headings";
import Loader from "../../components/Loader/Loader";
import Alert from "../../components/Alert/Alert";
import Card from "../../components/Card/Card";
import ChartTooltip from "../../components/ChartTooltip/ChartTooltip";
import { DashboardGrid, Section, SectionHeader } from "../../components/Layout/Layout";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { chartStyles, colors } from "../../constants/styling";
import {
  formatBank,
  formatDate,
  formatMoney,
  formatMonth,
  formatWeek,
} from "../../utils/utils";
import type { components } from "../../types/api-routes";
import Select from "../../components/Select/Select";
import { useChartStyles } from "../../hooks/useChartStyles";
import { toParams, type WalletQuery } from "./query";
import { useBankData } from "./useBankData";

type SummaryData = components["schemas"]["SummaryResponse"];

const INTERVALS = [
  { label: "Daily", value: "1", formatLabel: formatDate },
  { label: "Weekly", value: "7", formatLabel: formatWeek },
  { label: "Monthly", value: "30", formatLabel: formatMonth },
];

const CURRENCY = "EUR";

const Summary = ({ query }: { query: WalletQuery }) => {
  const chart = useChartStyles();
  const [interval, setInterval] = useState("7");

  const params = toParams(query);
  params.set("aggregate_days", interval);

  const { data, error, loading } = useBankData<SummaryData>(
    `summary?${params.toString()}`,
    "Failed to load summary",
    query.version,
  );

  const { bank, category, description } = query.filters;
  const balanceName = bank ? `${formatBank(bank)} Balance` : "Total Balance";
  const cashFlow = data?.chart_data.map((point) => ({
    ...point,
    outflow: -point.outflow,
  }));

  return (
    <>
      {loading && !data && <Loader text="Loading summary..." />}
      {error && <Alert text={error} type="error" />}

      {data && (
        <Section aria-busy={loading}>
          <SubHeader>Summary</SubHeader>
          <DashboardGrid>
            <Card
              title="Total In"
              value={formatMoney(data.summary.total_income, CURRENCY)}
            />
            <Card
              title="Total Out"
              value={formatMoney(-data.summary.total_spent, CURRENCY)}
            />
            <Card
              title="Net Savings"
              value={formatMoney(data.summary.net_savings, CURRENCY)}
            />
            <Card
              title="Own Transfers"
              value={formatMoney(data.summary.own_transfers, CURRENCY)}
            />
            <Card
              title={balanceName}
              note={data.summary.outdated
                .map(
                  ({ source, last_date }) =>
                    `${formatBank(source)} as of ${formatDate(last_date)}`,
                )
                .join(", ")}
              value={
                data.summary.balance == null
                  ? "-"
                  : formatMoney(data.summary.balance, CURRENCY)
              }
            />
          </DashboardGrid>
        </Section>
      )}

      {cashFlow && (
        <Section aria-busy={loading}>
          <SectionHeader>
            <SubHeader>Cash Flow</SubHeader>
            <Select
              label="Cash flow interval"
              value={interval}
              onChange={(value) => setInterval(value ?? "7")}
              options={INTERVALS}
            />
          </SectionHeader>
          <ResponsiveContainer width="100%" height={chartStyles.height}>
            <BarChart
              data={cashFlow}
              margin={chart.margin}
              stackOffset="sign"
            >
              <CartesianGrid {...chartStyles.grid} />
              <XAxis {...chart.dateAxis(cashFlow)} />
              <YAxis {...chart.yAxis(`Value (${CURRENCY})`)} />
              <Tooltip
                {...chart.tooltip}
                content={
                  <ChartTooltip
                    formatValue={(value) => formatMoney(value, CURRENCY)}
                    formatLabel={
                      INTERVALS.find(({ value }) => value === interval)
                        ?.formatLabel
                    }
                  />
                }
              />
              <Legend {...chartStyles.legend} />
              <ReferenceLine y={0} stroke={colors.charts.axis} />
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
              {!category && !description && (
                <Line
                  {...chart.line}
                  dataKey="balance"
                  stroke={colors.charts.primary}
                  dot={false}
                  name={balanceName}
                />
              )}
            </BarChart>
          </ResponsiveContainer>
        </Section>
      )}
    </>
  );
};

export default Summary;
