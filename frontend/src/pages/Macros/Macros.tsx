import { useState, type JSX } from "react";
import Card from "../../components/Card/Card";
import FilterBar from "../../components/FilterBar/FilterBar";
import GoalButton, {
  type HealthGoals,
} from "../../components/GoalButton/GoalButton";
import { colors } from "../../constants/styling";
import Loader from "../../components/Loader/Loader";
import Alert from "../../components/Alert/Alert";
import type { operations } from "../../types/api-routes";
import type { AlertData } from "../../types/types";
import { HiddenH1, SubHeader } from "../../components/Typography/Headings";
import {
  DashboardGrid,
  Section,
  SectionHeader,
} from "../../components/Layout/Layout";
import TrendChart from "../../components/TrendChart/TrendChart";
import { formatUnit } from "../../utils/utils";

const nutrients = [
  { key: "calories", label: "Calories", unit: "kcal" },
  { key: "protein", label: "Protein", unit: "g" },
  { key: "carbs", label: "Carbs", unit: "g" },
  { key: "fat", label: "Fat", unit: "g" },
  { key: "fiber", label: "Fiber", unit: "g" },
] as const;

const summaryCards = [
  { key: "total", title: "Total" },
  { key: "average_per_day", title: "Average per Day" },
  { key: "min_per_day", title: "Minimum per Day" },
  { key: "max_per_day", title: "Maximum per Day" },
  { key: "std_dev", title: "Standard Deviation" },
];

type MacrosData =
  operations["macros_history_api_health_macros_get"]["responses"][200]["content"]["application/json"];

const Macros = (): JSX.Element => {
  const [loading, setLoading] = useState(true);
  const [alert, setAlert] = useState<AlertData | null>(null);

  const [macrosData, setMacrosData] = useState<MacrosData>(null);
  const [goals, setGoals] = useState<HealthGoals | null>(null);

  const fetchData = async (startDate: string, endDate: string) => {
    setLoading(true);
    setAlert(null);
    setMacrosData(null);

    try {
      const params = new URLSearchParams({
        start_date: startDate,
        end_date: endDate,
      });
      const [macrosRes, goalsRes] = await Promise.all([
        fetch(`/api/health/macros?${params.toString()}`),
        fetch("/api/health/goals"),
      ]);
      if (!macrosRes.ok || !goalsRes.ok)
        throw new Error("Failed to fetch macros data");

      const macrosJson = (await macrosRes.json()) as MacrosData;
      if (macrosJson === null)
        setAlert({
          text: "No macros data found for this period",
          type: "info",
        });

      setGoals((await goalsRes.json()) as HealthGoals);
      setMacrosData(macrosJson);
    } catch {
      setAlert({ text: "Failed to load macros data", type: "error" });
      setMacrosData(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <HiddenH1>Macros</HiddenH1>

      <FilterBar source="Macros" onFilter={fetchData} />

      {loading && <Loader text="Loading macros data..." />}
      {alert && <Alert {...alert} />}

      {macrosData &&
        nutrients.map((nutrient) => {
          const data = macrosData[nutrient.key]?.daily ?? [];
          const summary = macrosData[nutrient.key]?.summary;
          if (data.length === 0) return null;

          return (
            <Section key={nutrient.key}>
              <SectionHeader>
                <SubHeader>{nutrient.label}</SubHeader>
                <GoalButton
                  metric={nutrient.key}
                  label={nutrient.label}
                  unit={nutrient.unit}
                  goal={goals?.[nutrient.key]}
                  onSaved={setGoals}
                />
              </SectionHeader>
              {summary && (
                <DashboardGrid>
                  {summaryCards.map(({ key, title }) => (
                    <Card
                      key={key}
                      title={title}
                      value={formatUnit(summary[key], nutrient.unit)}
                    />
                  ))}
                </DashboardGrid>
              )}

              <TrendChart
                data={data}
                label={nutrient.label}
                unit={nutrient.unit}
                color={colors.charts[nutrient.key]}
                goal={goals?.[nutrient.key]}
              />
            </Section>
          );
        })}
    </>
  );
};

export default Macros;
