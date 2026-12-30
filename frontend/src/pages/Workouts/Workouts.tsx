import { useState } from "react";
import FilterBar from "../../components/FilterBar/FilterBar";
import Loader from "../../components/Loader/Loader";
import Alert from "../../components/Alert/Alert";
import Card from "../../components/Card/Card";
import ChartTooltip from "../../components/ChartTooltip/ChartTooltip";
import {
  CalendarDay,
  CalendarTimeline,
  MonthContainer,
  CalendarGrid,
  MonthLabel,
  WeekdayHeader,
} from "./Workouts.styled";
import { chartStyles, colors } from "../../constants/styling";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import type { AlertData } from "../../types/types";
import type { operations } from "../../types/api-routes";
import { HiddenH1, SubHeader } from "../../components/Typography/Headings";
import { DashboardGrid, Section } from "../../components/Layout/Layout";
import { useChartStyles } from "../../hooks/useChartStyles";
import {
  formatDate,
  formatMonth,
  formatUnit,
  formatWeek,
  getIsoWeekStart,
  toInputDate,
} from "../../utils/utils";

type WorkoutStats =
  operations["workout_history_api_health_workouts_get"]["responses"][200]["content"]["application/json"];

const groupByMonth = (dailyStats: { date: string; duration: number }[]) => {
  return dailyStats.reduce(
    (acc, stat) => {
      const date = new Date(stat.date);
      const monthKey = `${date.getFullYear()}-${String(
        date.getMonth() + 1,
      ).padStart(2, "0")}`;
      if (!acc[monthKey]) acc[monthKey] = [];
      acc[monthKey].push(stat);
      return acc;
    },
    {} as Record<string, { date: string; duration: number }[]>,
  );
};

const generateCalendarRange = (
  dailyStats: { date: string; duration: number }[],
) => {
  if (!dailyStats.length) return [];

  const firstDate = new Date(dailyStats[0].date);
  const lastDate = new Date(dailyStats[dailyStats.length - 1].date);

  const calendar: {
    date?: Date;
    hasWorkout?: boolean;
    duration?: number;
    isPlaceholder?: boolean;
  }[] = [];
  const workouts = new Map(
    dailyStats.map((d) => [new Date(d.date).toDateString(), d.duration]),
  );

  const current = new Date(firstDate);

  const dayOfWeek = current.getDay();
  const offset = dayOfWeek === 0 ? 6 : dayOfWeek - 1;

  for (let i = 0; i < offset; i++) {
    calendar.push({
      isPlaceholder: true,
    });
  }

  while (current <= lastDate) {
    const duration = workouts.get(current.toDateString());
    calendar.push({
      date: new Date(current),
      hasWorkout: !!duration,
      duration,
    });
    current.setDate(current.getDate() + 1);
  }

  return calendar;
};

const Workouts = () => {
  const chart = useChartStyles();

  const [loading, setLoading] = useState(true);
  const [alert, setAlert] = useState<AlertData | null>(null);

  const [data, setData] = useState<WorkoutStats | null>(null);

  const fetchData = async (startDate: string, endDate: string) => {
    setLoading(true);
    setAlert(null);
    setData(null);

    try {
      const params = new URLSearchParams({
        start_date: startDate,
        end_date: endDate,
      });
      const url = `/api/health/workouts?${params.toString()}`;
      const res = await fetch(url);
      if (!res.ok) throw new Error("Failed to fetch workouts");

      const json = (await res.json()) as WorkoutStats;
      if (json === null)
        setAlert({ text: "No workouts data found for this period", type: "info" });
      setData(json);
    } catch {
      setAlert({ text: "Failed to load workouts data", type: "error" });
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  const weekdayData = Object.entries(data?.sessions_per_weekday ?? {}).map(
    ([day, count]) => ({ day, count }),
  );

  const periods = [
    {
      title: "Sessions per Week",
      formatLabel: formatWeek,
      sessions: Object.entries(data?.sessions_per_week ?? {}).map(
        ([week, count]) => ({ date: getIsoWeekStart(week), count }),
      ),
    },
    {
      title: "Sessions per Month",
      formatLabel: formatMonth,
      sessions: Object.entries(data?.sessions_per_month ?? {}).map(
        ([month, count]) => ({ date: `${month}-01`, count }),
      ),
    },
  ];

  const monthlyStats = groupByMonth(data?.daily_stats ?? []);

  return (
    <>
      <HiddenH1>Workouts</HiddenH1>

      <FilterBar source="Workouts" onFilter={fetchData} />

      {loading && <Loader text="Loading workouts data..." />}
      {alert && <Alert {...alert} />}

      {data && (
        <>
          <Section>
            <SubHeader>Summary</SubHeader>
            <DashboardGrid>
              <Card title="Total Sessions" value={data.total_sessions} />
              <Card
                title="Total Duration"
                value={formatUnit(data.total_duration_min, "min")}
              />
              <Card
                title="Average Duration"
                value={formatUnit(data.avg_session_duration_min, "min")}
              />
              <Card
                title="Longest Session"
                value={formatUnit(data.longest_session_min, "min")}
              />
              <Card
                title="Longest Streak"
                value={formatUnit(
                  data.longest_streak_days,
                  data.longest_streak_days === 1 ? "day" : "days",
                )}
              />
            </DashboardGrid>
          </Section>

          <Section>
            <SubHeader>Calendar</SubHeader>
            <CalendarTimeline
              ref={(timeline) => {
                if (timeline) timeline.scrollLeft = timeline.scrollWidth;
              }}
            >
              {Object.entries(monthlyStats).map(([monthKey, monthStats]) => {
                const firstDate = new Date(monthStats[0].date);
                const monthLabel = firstDate.toLocaleString("en-GB", {
                  month: "long",
                  year: "numeric",
                });

                const calendar = generateCalendarRange(monthStats);

                return (
                  <MonthContainer key={monthKey}>
                    <MonthLabel>{monthLabel}</MonthLabel>
                    <WeekdayHeader>
                      {["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map(
                        (d) => (
                          <div key={d}>{d}</div>
                        ),
                      )}
                    </WeekdayHeader>
                    <CalendarGrid>
                      {calendar.map((d, i) =>
                        d.isPlaceholder ? (
                          <CalendarDay
                            key={i}
                            hasWorkout={false}
                            style={{ visibility: "hidden" }}
                          >
                            &nbsp;
                          </CalendarDay>
                        ) : (
                          <CalendarDay
                            key={i}
                            hasWorkout={d.hasWorkout}
                            title={
                              d.hasWorkout
                                ? `${formatDate(toInputDate(d.date!))} - ${d.duration} min`
                                : undefined
                            }
                          >
                            {d.date!.getDate()}
                          </CalendarDay>
                        ),
                      )}
                    </CalendarGrid>
                  </MonthContainer>
                );
              })}
            </CalendarTimeline>
          </Section>

          <Section>
            <SubHeader>Sessions by Weekday</SubHeader>
            <ResponsiveContainer width="100%" height={chartStyles.height}>
              <BarChart data={weekdayData} margin={chart.margin}>
                <CartesianGrid {...chartStyles.grid} />
                <XAxis {...chart.xAxis} dataKey="day" />
                <YAxis {...chart.yAxis("Sessions")} allowDecimals={false} />
                <Tooltip {...chart.tooltip} content={<ChartTooltip />} />
                <Bar dataKey="count" fill={colors.accent} name="Sessions" />
              </BarChart>
            </ResponsiveContainer>
          </Section>

          {periods.map(
            ({ title, formatLabel, sessions }) =>
              sessions.length >= 2 && (
                <Section key={title}>
                  <SubHeader>{title}</SubHeader>
                  <ResponsiveContainer width="100%" height={chartStyles.height}>
                    <LineChart data={sessions} margin={chart.margin}>
                      <CartesianGrid {...chartStyles.grid} />
                      <XAxis {...chart.dateAxis(sessions)} />
                      <YAxis
                        {...chart.yAxis("Sessions")}
                        allowDecimals={false}
                      />
                      <Tooltip
                        {...chart.tooltip}
                        content={<ChartTooltip formatLabel={formatLabel} />}
                      />
                      <Line
                        {...chart.line}
                        dataKey="count"
                        stroke={colors.accent}
                        name="Sessions"
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </Section>
              ),
          )}
        </>
      )}
    </>
  );
};

export default Workouts;
