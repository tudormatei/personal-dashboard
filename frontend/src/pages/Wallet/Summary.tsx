import { useEffect, useState } from "react";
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
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { chartStyles, colors } from "../../constants/styling";
import {
  formatDate,
  formatMoney,
  formatMonth,
  formatWeek,
} from "../../utils/utils";
import type { operations } from "../../types/api-routes";
import type { AlertData, DateRange } from "../../types/types";
import Select from "../../components/Select/Select";
import { useChartStyles } from "../../hooks/useChartStyles";

type SummaryData =
  operations["summary_api_bank_summary_get"]["responses"][200]["content"]["application/json"];

const INTERVALS = [
  { label: "Daily", value: "1", formatLabel: formatDate },
  { label: "Weekly", value: "7", formatLabel: formatWeek },
  { label: "Monthly", value: "30", formatLabel: formatMonth },
];

const Summary = ({ range }: { range: DateRange }) => {
  const chart = useChartStyles();

  const [data, setData] = useState<SummaryData>(null);
  const [loading, setLoading] = useState(false);
  const [alert, setAlert] = useState<AlertData | null>(null);
  const currency = "EUR";

  const [aggregateDays, setAggregateDays] = useState<string | null>("7");
  const [shownInterval, setShownInterval] = useState<string | null>("7");

  useEffect(() => {
    let active = true;

    const fetchSummary = async () => {
      setLoading(true);
      setAlert(null);

      const params = new URLSearchParams({
        start_date: range.start,
        end_date: range.end,
      });
      if (aggregateDays !== null) params.set("aggregate_days", aggregateDays);

      try {
        const res = await fetch(`/api/bank/summary?${params.toString()}`);
        if (!res.ok) throw new Error();

        const json = (await res.json()) as SummaryData;
        if (!active) return;

        if (json === null)
          setAlert({
            text: "No wallet data found for this period",
            type: "info",
          });
        setData(json);
        setShownInterval(aggregateDays);
      } catch {
        if (!active) return;
        setAlert({ text: "Failed to load summary", type: "error" });
        setData(null);
      } finally {
        if (active) setLoading(false);
      }
    };

    void fetchSummary();
    return () => {
      active = false;
    };
  }, [range, aggregateDays]);

  return (
    <>
      {data && (
        <Section>
          <SubHeader>Summary</SubHeader>
          <DashboardGrid>
            <Card
              title="Total In"
              value={formatMoney(data.summary.total_income, currency)}
            />
            <Card
              title="Total Out"
              value={formatMoney(-data.summary.total_spent, currency)}
            />
            <Card
              title="Net Savings"
              value={formatMoney(data.summary.net_savings, currency)}
            />
            <Card title="Currency" value={currency} />
          </DashboardGrid>
        </Section>
      )}

      {loading && <Loader text="Loading summary..." />}
      {alert && <Alert {...alert} />}

      {data && (
        <Section>
          <SectionHeader>
            <SubHeader>Cash Flow</SubHeader>
            <Select
              label="Cash flow interval"
              value={aggregateDays}
              onChange={setAggregateDays}
              options={INTERVALS}
            />
          </SectionHeader>
          <ResponsiveContainer width="100%" height={chartStyles.height}>
            <BarChart data={data.chart_data} margin={chart.margin}>
              <CartesianGrid {...chartStyles.grid} />
              <XAxis {...chart.dateAxis(data.chart_data)} />
              <YAxis {...chart.yAxis(`Value (${currency})`)} />
              <Tooltip
                {...chart.tooltip}
                content={
                  <ChartTooltip
                    formatValue={(value) => formatMoney(value, currency)}
                    formatLabel={
                      INTERVALS.find(({ value }) => value === shownInterval)
                        ?.formatLabel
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
              <Line
                {...chart.line}
                dataKey="unified_balance"
                stroke={colors.charts.primary}
                dot={false}
                name="Total Value"
              />
            </BarChart>
          </ResponsiveContainer>
        </Section>
      )}
    </>
  );
};

export default Summary;
