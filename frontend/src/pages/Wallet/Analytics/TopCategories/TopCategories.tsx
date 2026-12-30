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
import { Section, SplitGrid } from "../../../../components/Layout/Layout";
import Table from "../../../../components/Table/Table";
import { SubHeader } from "../../../../components/Typography/Headings";
import { chartStyles, colors } from "../../../../constants/styling";
import { useChartStyles } from "../../../../hooks/useChartStyles";
import type { operations } from "../../../../types/api-routes";
import { formatMoney, formatMonth, formatNumber } from "../../../../utils/utils";

type TopCategoriesReponse = NonNullable<
  operations["get_top_categories_api_bank_top_categories_get"]["responses"][200]["content"]["application/json"]
>;

const changeColor = (change: number | null | undefined) => {
  if (!change) return colors.textMuted;
  return change > 0 ? colors.charts.loss : colors.charts.profit;
};

const TopCategories = ({
  topCategories,
}: {
  topCategories: TopCategoriesReponse;
}) => {
  const chart = useChartStyles();
  const month = formatMonth(topCategories.period.current);

  return (
    <SplitGrid columns="1fr 1fr">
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
            <Bar dataKey="amount_current" name="Spent" fill={colors.accent} />
          </BarChart>
        </ResponsiveContainer>
      </Section>

      <Section>
        <SubHeader>Compared to the Same Days Last Month</SubHeader>
        <Table
          empty="No spending found for this period"
          headers={[
            "Category",
            { label: "Spent (EUR)", className: "number" },
            { label: "Last Month (EUR)", className: "number" },
            { label: "Change", className: "number" },
          ]}
        >
          {topCategories.top_categories.map((category) => (
            <tr key={category.category}>
              <td className="wrap">{category.category}</td>
              <td className="number">{formatMoney(category.amount_current)}</td>
              <td className="number">{formatMoney(category.amount_prev)}</td>
              <td
                className="number"
                style={{ color: changeColor(category.percent_change) }}
              >
                {category.percent_change === null
                  ? "-"
                  : `${formatNumber(category.percent_change)}%`}
              </td>
            </tr>
          ))}
        </Table>
      </Section>
    </SplitGrid>
  );
};

export default TopCategories;
