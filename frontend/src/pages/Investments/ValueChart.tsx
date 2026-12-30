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
import ChartTooltip from "../../components/ChartTooltip/ChartTooltip";
import { Section } from "../../components/Layout/Layout";
import { SubHeader } from "../../components/Typography/Headings";
import { chartStyles } from "../../constants/styling";
import { useChartStyles } from "../../hooks/useChartStyles";
import { formatDate, formatMoney } from "../../utils/utils";

type ValueChartProps = {
  data: { date: string }[];
  lines: { key: string; name: string; color: string }[];
  currency: string;
};

const ValueChart = ({ data, lines, currency }: ValueChartProps) => {
  const chart = useChartStyles();

  return (
    <Section>
      <SubHeader>Portfolio Value Over Time</SubHeader>
      <ResponsiveContainer width="100%" height={chartStyles.height}>
        <LineChart data={data} margin={chart.margin}>
          <CartesianGrid {...chartStyles.grid} />
          <XAxis {...chart.dateAxis(data)} />
          <YAxis {...chart.yAxis(`Value (${currency})`)} />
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
          {lines.map(({ key, name, color }) => (
            <Line
              key={key}
              {...chart.thinLine}
              dataKey={key}
              stroke={color}
              name={name}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </Section>
  );
};

export default ValueChart;
