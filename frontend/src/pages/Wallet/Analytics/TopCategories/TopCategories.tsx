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
import type { components } from "../../../../types/api-routes";
import { formatMoney, formatNumber } from "../../../../utils/utils";

const SHOWN_CATEGORIES = 5;

type TopCategoriesProps = {
  categories: components["schemas"]["CategoryBreakdown"][];
};

const TopCategories = ({ categories }: TopCategoriesProps) => {
  const chart = useChartStyles();
  const top = categories
    .slice(0, SHOWN_CATEGORIES)
    .map(({ category, subcategory, value }) => ({
      name: subcategory ?? category,
      amount: value,
    }));

  return (
    <Section>
      <SubHeader>
        Top 5 Spending{" "}
        {categories[0].subcategory ? "Subcategories" : "Categories"}
      </SubHeader>
      <ResponsiveContainer width="100%" height={chartStyles.height}>
        <BarChart
          data={top}
          layout="vertical"
          margin={chart.margin}
        >
          <CartesianGrid {...chartStyles.grid} />
          <XAxis {...chart.xAxis} type="number" tickFormatter={formatNumber} />
          <YAxis {...chart.categoryAxis} dataKey="name" />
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
