import { useState, type FormEvent } from "react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ReferenceLine,
} from "recharts";
import Loader from "../../components/Loader/Loader";
import Alert from "../../components/Alert/Alert";
import Card from "../../components/Card/Card";
import ChartTooltip from "../../components/ChartTooltip/ChartTooltip";
import { chartStyles, colors, typography } from "../../constants/styling";
import {
  formatDate,
  formatMoney,
  formatNumber,
} from "../../utils/utils";
import { Field } from "../../components/EditForm/EditForm.styled";
import Input from "../../components/Input/Input";
import Button from "../../components/Button/Button";
import type { components, operations } from "../../types/api-routes";
import type { AlertData } from "../../types/types";
import { DashboardGrid, Section } from "../../components/Layout/Layout";
import { SubHeader } from "../../components/Typography/Headings";
import { useChartStyles } from "../../hooks/useChartStyles";

type MonteCarloResponse =
  operations["get_monte_carlo_simulation_result_api_investments_monte_carlo_simulations__job_id__get"]["responses"][200]["content"]["application/json"];

type MonteCarloResult = components["schemas"]["MonteCarloResult"];

type TWRPoint = components["schemas"]["TimeWeightedReturnItem"];

type MonteCarloSimulationProps = {
  startValue: number;
  twrSeries: TWRPoint[];
  currency: string;
};

const PROJECTIONS = [
  { key: "p5", name: "5th percentile" },
  { key: "p25", name: "25th percentile" },
  { key: "p50", name: "Median" },
  { key: "p75", name: "75th percentile" },
  { key: "p95", name: "95th percentile" },
  { key: "baseline", name: "Baseline" },
] as const;

const INITIAL_PARAMS = {
  monthlyDeposit: "200",
  monthlyWithdrawal: "0",
  daysAhead: "100",
  sims: "5000",
  targetValue: "",
};

const FIELDS: {
  key: keyof typeof INITIAL_PARAMS;
  label: string;
  min: number;
  max?: number;
  money?: boolean;
  optional?: boolean;
}[] = [
  { key: "monthlyDeposit", label: "Monthly Deposit", min: 0, money: true },
  { key: "monthlyWithdrawal", label: "Monthly Withdrawal", min: 0, money: true },
  { key: "daysAhead", label: "Trading Days Ahead", min: 1, max: 2520 },
  { key: "sims", label: "Simulations", min: 1, max: 100000 },
  {
    key: "targetValue",
    label: "Target Value",
    min: 1,
    money: true,
    optional: true,
  },
];

const MonteCarloSimulation = ({
  startValue,
  twrSeries,
  currency,
}: MonteCarloSimulationProps) => {
  const chart = useChartStyles();

  const [loading, setLoading] = useState(false);
  const [alert, setAlert] = useState<AlertData | null>(null);

  const [data, setData] = useState<MonteCarloResult | null>(null);

  const [params, setParams] = useState(INITIAL_PARAMS);

  const startSimulation = async (event: FormEvent) => {
    event.preventDefault();
    if (loading) return;

    setLoading(true);
    setAlert(null);
    setData(null);

    try {
      const res = await fetch("/api/investments/monte-carlo-simulations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          start_value: startValue,
          twr_series: twrSeries,
          monthly_deposit: Number(params.monthlyDeposit),
          monthly_withdrawal: Number(params.monthlyWithdrawal),
          days_ahead: Number(params.daysAhead),
          sims: Number(params.sims),
          target_value: params.targetValue ? Number(params.targetValue) : null,
        }),
      });

      if (!res.ok) throw new Error("Failed to start simulation");

      let job = (await res.json()) as MonteCarloResponse;

      while (job.status === "running") {
        await new Promise((resolve) => setTimeout(resolve, 1000));

        const jobResponse = await fetch(
          `/api/investments/monte-carlo-simulations/${job.job_id}`,
        );
        if (!jobResponse.ok) throw new Error("Failed to fetch simulation");

        job = (await jobResponse.json()) as MonteCarloResponse;
      }

      if (job.status === "failed" || !job.result)
        throw new Error("Simulation failed");

      setData(job.result);
    } catch {
      setAlert({
        text: "Failed to run simulation. Check the inputs and try again.",
        type: "error",
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <Section>
      <SubHeader>Monte Carlo Simulation</SubHeader>

      <DashboardGrid as="form" onSubmit={startSimulation}>
        {FIELDS.map(({ key, label, min, max, money, optional }) => {
          const notes = [money && currency, optional && "optional"]
            .filter(Boolean)
            .join(", ");

          return (
            <Field key={key}>
              {notes ? `${label} (${notes})` : label}
              <Input
                type="number"
                min={min}
                max={max}
                step={money ? "any" : 1}
                required={!optional}
                value={params[key]}
                onChange={(e) =>
                  setParams((prev) => ({ ...prev, [key]: e.target.value }))
                }
              />
            </Field>
          );
        })}
        <Button
          style={{ alignSelf: "end" }}
          type="submit"
          loading={loading}
        >
          Start Simulation
        </Button>
      </DashboardGrid>

      {loading && <Loader text="Running simulation..." />}
      {alert && <Alert {...alert} />}

      {data?.portfolioProjection && (
        <>
          <DashboardGrid>
            <Card
              title="Baseline Start Value"
              value={formatMoney(startValue, currency)}
            />
            <Card
              title="Baseline End Value"
              value={formatMoney(
                data.portfolioProjection.at(-1)?.baseline,
                currency,
              )}
            />
            <Card
              title="Median End Value"
              value={formatMoney(
                data.portfolioProjection.at(-1)?.p50,
                currency,
              )}
            />
            {data.goalAchievement && (
              <Card
                title="Probability of Reaching Target"
                value={`${formatNumber(data.goalAchievement.successProbability)}%`}
              />
            )}
          </DashboardGrid>

          <ResponsiveContainer width="100%" height={chartStyles.height}>
            <LineChart data={data.portfolioProjection} margin={chart.margin}>
              <CartesianGrid {...chartStyles.grid} />
              <XAxis {...chart.dateAxis(data.portfolioProjection)} />
              <YAxis
                {...chart.yAxis(`Value (${currency})`)}
                domain={["auto", "auto"]}
              />
              <Tooltip
                {...chart.tooltip}
                content={
                  <ChartTooltip
                    formatValue={(value) => formatMoney(value, currency)}
                    formatLabel={formatDate}
                  />
                }
              />
              <Legend {...chartStyles.legend} />
              {PROJECTIONS.map(({ key, name }) => (
                <Line
                  {...chart.thinLine}
                  key={key}
                  dataKey={key}
                  stroke={colors.charts[key]}
                  name={name}
                />
              ))}
              {data.goalAchievement && (
                <ReferenceLine
                  y={data.goalAchievement.targetValue}
                  label={{
                    value: "Target",
                    style: {
                      color: colors.textPrimary,
                      fontWeight: typography.fontWeight.bold,
                      fontSize: typography.fontSize.sm,
                    },
                  }}
                  stroke={colors.charts.profit}
                  strokeDasharray="3 3"
                />
              )}
            </LineChart>
          </ResponsiveContainer>
        </>
      )}
    </Section>
  );
};

export default MonteCarloSimulation;
