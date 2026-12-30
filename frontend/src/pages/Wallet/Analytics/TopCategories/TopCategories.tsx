import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import ChartTooltip from "../../../../components/ChartTooltip/ChartTooltip";
import { Section } from "../../../../components/Layout/Layout";
import { SubHeader } from "../../../../components/Typography/Headings";
import { chartStyles, colors } from "../../../../constants/styling";
import { useChartStyles } from "../../../../hooks/useChartStyles";
import type { operations } from "../../../../types/api-routes";
import { formatMoney, formatMonth, formatNumber } from "../../../../utils/utils";

type TopCategoriesReponse = NonNullable<
  operations["get_top_categories_api_bank_top_categories_get"]["responses"][200]["content"]["application/json"]
>;

const TopCategories = ({
  topCategories,
}: {
  topCategories: TopCategoriesReponse;
}) => {
  const chart = useChartStyles();
  const month = formatMonth(topCategories.month);

  return (
    <Section>
      <SubHeader>Top 5 Spending Categories ({month})</SubHeader>
      <ResponsiveContainer width="100%" height={chartStyles.height}>
        <BarChart
          data={topCategories.top_categories}
          layout="vertical"
          margin={chart.margin}
        >
          <CartesianGrid {...chartStyles.grid} />
          <XAxis {...chart.xAxis} type="number" tickFormatter={formatNumber} />
          <YAxis {...chart.categoryAxis} dataKey="category" />
          <Tooltip
            {...chart.tooltip}
            content={
              <ChartTooltip formatValue={(value) => formatMoney(value, "EUR")} />
            }
          />
          <Bar dataKey="amount" name="Spent" fill={colors.accent} />
        </BarChart>
      </ResponsiveContainer>
    </Section>
  );
};

export default TopCategories;
