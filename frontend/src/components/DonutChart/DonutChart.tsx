import {
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";

import { chartStyles, colors } from "../../constants/styling";
import { useChartStyles } from "../../hooks/useChartStyles";
import { formatMoney, formatNumber } from "../../utils/utils";
import { TooltipBox } from "../ChartTooltip/ChartTooltip";

export type Slice = {
  name: string;
  amount: number;
  share: number;
  color?: string;
  original?: { amount: number; currency: string };
};

type DonutChartProps = {
  data: Slice[];
  currency: string;
};

type SliceTooltipProps = {
  currency: string;
  active?: boolean;
  payload?: { payload: Slice }[];
};

const SliceTooltip = ({ currency, active, payload }: SliceTooltipProps) => {
  const slice = payload?.[0]?.payload;
  if (!active || !slice) return null;

  const converted = formatMoney(slice.amount, currency);

  return (
    <TooltipBox
      title={slice.name}
      rows={[
        {
          name: "Amount",
          value: slice.original
            ? formatMoney(slice.original.amount, slice.original.currency)
            : converted,
          color: slice.color,
        },
        ...(slice.original ? [{ name: `In ${currency}`, value: converted }] : []),
        { name: "Share", value: `${formatNumber(slice.share)}%` },
      ]}
    />
  );
};

const DonutChart = ({ data, currency }: DonutChartProps) => {
  const chart = useChartStyles();
  const slices = data.map((slice, index) => ({
    ...slice,
    color: slice.color ?? colors.charts.pie[index % colors.charts.pie.length],
  }));

  return (
    <ResponsiveContainer width="100%" height={chartStyles.height}>
      <PieChart>
        <Pie
          data={slices}
          dataKey="share"
          nameKey="name"
          outerRadius="80%"
          innerRadius="48%"
          stroke="none"
        >
          {slices.map(({ name, color }) => (
            <Cell key={name} fill={color} />
          ))}
        </Pie>
        <Tooltip
          {...chart.tooltip}
          content={<SliceTooltip currency={currency} />}
        />
        <Legend {...chartStyles.legend} />
      </PieChart>
    </ResponsiveContainer>
  );
};

export default DonutChart;
