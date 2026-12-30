import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { chartStyles, colors } from "../../constants/styling";
import { useChartStyles } from "../../hooks/useChartStyles";
import {
  formatTimestamp,
  formatUnit,
} from "../../utils/utils";
import ChartTooltip from "../ChartTooltip/ChartTooltip";

type TrendPoint = {
  date: string;
  value: number;
  ma7?: number | null;
  ma30?: number | null;
  ma90?: number | null;
};

type TrendChartProps = {
  data: TrendPoint[];
  label: string;
  unit: string;
  color: string;
  goal?: number | null;
};

const AVERAGES = [
  { key: "ma7", name: "7-day average" },
  { key: "ma30", name: "30-day average" },
  { key: "ma90", name: "90-day average" },
] as const;

const getTimestamp = (point: TrendPoint) => Date.parse(point.date);

const TrendChart = ({ data, label, unit, color, goal }: TrendChartProps) => {
  const chart = useChartStyles();
  const dateAxis = chart.dateAxis(data);

  return (
    <ResponsiveContainer width="100%" height={chartStyles.height}>
      <LineChart data={data} margin={chart.margin}>
        <CartesianGrid {...chartStyles.grid} />
        <XAxis
          {...dateAxis}
          dataKey={getTimestamp}
          type="number"
          scale="time"
          domain={["dataMin", "dataMax"]}
          ticks={data.map(getTimestamp)}
          tickFormatter={(timestamp) =>
            dateAxis.tickFormatter(new Date(timestamp).toISOString())
          }
        />
        <YAxis {...chart.yAxis(`${label} (${unit})`)} domain={["auto", "auto"]} />
        <Tooltip
          {...chart.tooltip}
          content={
            <ChartTooltip
              formatValue={(value) => formatUnit(value, unit)}
              formatLabel={formatTimestamp}
            />
          }
        />
        <Legend {...chartStyles.legend} />
        <Line {...chart.line} dataKey="value" stroke={color} name={label} />
        {AVERAGES.filter(
          ({ key }) => data.filter((point) => point[key] != null).length >= 2,
        ).map(({ key, name }) => (
          <Line
            {...chart.thinLine}
            key={key}
            dataKey={key}
            stroke={colors.charts[key]}
            name={name}
          />
        ))}
        {goal != null && (
          <Line
            {...chart.thinLine}
            activeDot={false}
            dataKey={() => goal}
            stroke={colors.textPrimary}
            strokeDasharray="4 4"
            name="Goal"
          />
        )}
      </LineChart>
    </ResponsiveContainer>
  );
};

export default TrendChart;
