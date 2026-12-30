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

import ChartTooltip from "../../components/ChartTooltip/ChartTooltip";
import { chartStyles, colors } from "../../constants/styling";
import { useChartStyles } from "../../hooks/useChartStyles";
import { formatMonth, formatUnit } from "../../utils/utils";
import type { Activity } from "./ActivityRow";

const MONTHS = 12;

type MonthHours = { month: string; hours: number[] };

const formatHours = (hours: number) => formatUnit(hours, "h");

const formatShortMonth = (month: string) =>
  new Date(`${month}-01T00:00:00`).toLocaleDateString("en-GB", {
    month: "short",
  });

const barColors = [
  colors.accent,
  ...colors.charts.pie.filter((color) => color !== colors.accent),
];

const hoursPerMonth = (activities: Activity[]): MonthHours[] => {
  const now = new Date();

  return Array.from({ length: MONTHS }, (_, index) => {
    const month = new Date(
      now.getFullYear(),
      now.getMonth() - MONTHS + 1 + index,
      1,
    );
    const key = month.toLocaleDateString("en-CA").slice(0, 7);

    return {
      month: key,
      hours: activities.map(({ history }) =>
        history
          .filter((entry) => entry.date.startsWith(key))
          .reduce((sum, entry) => sum + entry.hours, 0),
      ),
    };
  });
};

const HoursChart = ({ activities }: { activities: Activity[] }) => {
  const chart = useChartStyles();

  return (
    <ResponsiveContainer width="100%" height={chartStyles.height}>
      <BarChart data={hoursPerMonth(activities)} margin={chart.margin}>
        <CartesianGrid {...chartStyles.grid} />
        <XAxis
          {...chart.xAxis}
          dataKey="month"
          tickFormatter={formatShortMonth}
        />
        <YAxis {...chart.yAxis("Hours")} />
        <Tooltip
          {...chart.tooltip}
          content={
            <ChartTooltip
              formatValue={formatHours}
              formatLabel={formatMonth}
              getExtraRows={({ hours }: MonthHours) => [
                {
                  name: "Total",
                  value: formatHours(hours.reduce((sum, h) => sum + h, 0)),
                },
              ]}
            />
          }
        />
        <Legend {...chartStyles.legend} />
        {activities.map(({ id, name }, index) => (
          <Bar
            key={id}
            name={name}
            dataKey={(month) => month.hours[index]}
            stackId="hours"
            fill={barColors[index % barColors.length]}
          />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
};

export default HoursChart;
