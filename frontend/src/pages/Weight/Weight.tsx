import { useState, type JSX } from "react";
import Card from "../../components/Card/Card";
import FilterBar from "../../components/FilterBar/FilterBar";
import GoalButton from "../../components/GoalButton/GoalButton";
import { colors } from "../../constants/styling";
import Loader from "../../components/Loader/Loader";
import Alert from "../../components/Alert/Alert";
import type { operations } from "../../types/api-routes";
import type { AlertData, DateRange } from "../../types/types";
import { formatNumber, formatUnit } from "../../utils/utils";
import { HiddenH1, SubHeader } from "../../components/Typography/Headings";
import {
  DashboardGrid,
  Section,
  SectionHeader,
} from "../../components/Layout/Layout";
import ProgressBar from "../../components/ProgressBar/ProgressBar";
import TrendChart from "../../components/TrendChart/TrendChart";

type WeightResponse =
  operations["weight_history_api_health_weight_get"]["responses"][200]["content"]["application/json"];

type MaintenanceEstimate =
  operations["maintenance_calories_api_health_maintenance_get"]["responses"][200]["content"]["application/json"];

const fetchMaintenance = async ({
  start,
  end,
}: DateRange): Promise<MaintenanceEstimate> => {
  const params = new URLSearchParams({ start_date: start, end_date: end });
  const response = await fetch(`/api/health/maintenance?${params.toString()}`);
  if (!response.ok) throw new Error("Failed to fetch maintenance data");

  return (await response.json()) as MaintenanceEstimate;
};

const Weight = (): JSX.Element => {
  const [loading, setLoading] = useState(true);
  const [alert, setAlert] = useState<AlertData | null>(null);

  const [weightData, setWeightData] = useState<WeightResponse>(null);
  const [maintenanceData, setMaintenanceData] =
    useState<MaintenanceEstimate>(null);
  const [range, setRange] = useState<DateRange | null>(null);

  const fetchWeight = async (startDate: string, endDate: string) => {
    setLoading(true);
    setAlert(null);
    setRange({ start: startDate, end: endDate });
    setWeightData(null);
    setMaintenanceData(null);

    try {
      const params = new URLSearchParams({
        start_date: startDate,
        end_date: endDate,
      });
      const [weightResponse, maintenanceJson] = await Promise.all([
        fetch(`/api/health/weight?${params.toString()}`),
        fetchMaintenance({ start: startDate, end: endDate }),
      ]);
      if (!weightResponse.ok) throw new Error("Failed to fetch weight data");

      const weightJson = (await weightResponse.json()) as WeightResponse;

      if (maintenanceJson === null)
        setAlert({
          text: "No maintenance data found for this period",
          type: "info",
        });
      if (weightJson === null)
        setAlert({
          text: "No weight data found for this period",
          type: "info",
        });

      setWeightData(weightJson);
      setMaintenanceData(maintenanceJson);
    } catch {
      setAlert({ text: "Failed to load weight data", type: "error" });
      setWeightData(null);
      setMaintenanceData(null);
    } finally {
      setLoading(false);
    }
  };

  const refreshProgress = async () => {
    if (!range) return;

    try {
      setMaintenanceData(await fetchMaintenance(range));
    } catch {
      setAlert({ text: "Failed to load weight progress", type: "error" });
    }
  };

  const weightMetrics = maintenanceData?.weight_metrics;
  const calorieMetrics = maintenanceData?.calorie_metrics;

  const goalButton = (
    <GoalButton
      metric="weight"
      label="Weight"
      unit="kg"
      goal={weightMetrics?.goal_weight}
      onSaved={refreshProgress}
    />
  );

  return (
    <>
      <HiddenH1>Weight</HiddenH1>

      <FilterBar source="Weight" onFilter={fetchWeight} />

      {loading && <Loader text="Loading weight data..." />}
      {alert && <Alert {...alert} />}

      {weightMetrics && (
        <Section>
          <SubHeader>Summary</SubHeader>
          <DashboardGrid>
            <Card
              title="Start Weight"
              value={formatUnit(weightMetrics.start_weight, "kg")}
            />
            <Card
              title="Current Weight"
              value={formatUnit(weightMetrics.current_weight, "kg")}
            />
            <Card
              title="Total Change"
              value={formatUnit(weightMetrics.total_weight_change, "kg")}
            />
            <Card
              title="Trend per Day"
              value={formatUnit(weightMetrics.kg_per_day, "kg", 3)}
            />
            <Card
              title="Trend per Week"
              value={formatUnit(weightMetrics.kg_per_week, "kg")}
            />
            <Card
              title="Trend per Month"
              value={formatUnit(weightMetrics.kg_per_month, "kg")}
            />
          </DashboardGrid>
        </Section>
      )}

      {calorieMetrics && (
        <Section>
          <SubHeader>Calories</SubHeader>
          <DashboardGrid>
            <Card
              title="Maintenance per Day"
              value={formatUnit(
                calorieMetrics.estimated_maintenance_calories,
                "kcal",
              )}
            />
            <Card
              title="Average per Day"
              value={formatUnit(calorieMetrics.avg_daily_calories, "kcal")}
            />
          </DashboardGrid>
        </Section>
      )}

      {weightMetrics && (
        <Section>
          {weightMetrics.goal_weight === null ? (
            <SectionHeader>
              <SubHeader>Weight Progress (No goal yet)</SubHeader>
              {goalButton}
            </SectionHeader>
          ) : (
            <ProgressBar
              label="Weight Progress"
              unit="kg"
              start={formatNumber(weightMetrics.start_weight)}
              progress={weightMetrics.progress_pct ?? 0}
              current={formatNumber(weightMetrics.current_weight)}
              goal={formatNumber(weightMetrics.goal_weight)}
              goalDate={weightMetrics.estimated_goal_date}
              action={goalButton}
            />
          )}
        </Section>
      )}

      {weightData && weightData.length > 0 && (
        <Section>
          <SubHeader>Weight</SubHeader>
          <TrendChart
            data={weightData}
            label="Weight"
            unit="kg"
            color={colors.charts.weightLine}
          />
        </Section>
      )}
    </>
  );
};

export default Weight;
