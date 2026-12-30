import {
  CartesianGrid,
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
import { chartStyles, colors } from "../../constants/styling";
import { useChartStyles } from "../../hooks/useChartStyles";
import type { components } from "../../types/api-routes";
import { formatDate, formatNumber } from "../../utils/utils";

type GrowthChartProps = {
  series: components["schemas"]["TimeWeightedReturnItem"][];
};

const GrowthChart = ({ series }: GrowthChartProps) => {
  const chart = useChartStyles();
  const min = Math.min(...series.map(({ twr }) => twr));
  const max = Math.max(...series.map(({ twr }) => twr));
  const zeroOffset = `${(max / (max - min)) * 100}%`;
  const hasLoss = min < 0;
  const hasProfit = max > 0;

  return (
    <Section>
      <SubHeader>Portfolio Growth % Over Time</SubHeader>
      <ResponsiveContainer width="100%" height={chartStyles.height}>
        <LineChart data={series} margin={chart.margin}>
          <CartesianGrid {...chartStyles.grid} />
          <XAxis {...chart.dateAxis(series)} />
          <YAxis {...chart.yAxis("Growth (%)")} />
          <Tooltip
            {...chart.tooltip}
            content={
              <ChartTooltip
                formatValue={(value) => `${formatNumber(value)}%`}
                formatLabel={formatDate}
                getColor={(value) =>
                  value < 0 ? colors.charts.loss : colors.charts.profit
                }
              />
            }
          />
          <defs>
            <linearGradient id="lineGradient" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset={zeroOffset} stopColor={colors.charts.profit} />
              <stop offset={zeroOffset} stopColor={colors.charts.loss} />
            </linearGradient>
          </defs>

          <Line
            {...chart.thinLine}
            dataKey="twr"
            stroke={
              hasLoss && hasProfit
                ? "url(#lineGradient)"
                : hasLoss
                  ? colors.charts.loss
                  : colors.charts.profit
            }
            name="Growth"
          />
        </LineChart>
      </ResponsiveContainer>
    </Section>
  );
};

export default GrowthChart;
