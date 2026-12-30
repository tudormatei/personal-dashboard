import DonutChart from "../../../components/DonutChart/DonutChart";
import { Section } from "../../../components/Layout/Layout";
import { SubHeader } from "../../../components/Typography/Headings";
import type { operations } from "../../../types/api-routes";
import { formatMoney, getCategoryColor } from "../../../utils/utils";

type CategoriesPieResponse = NonNullable<
  operations["get_categories_pie_api_bank_categories_pie_get"]["responses"][200]["content"]["application/json"]
>;

const CategoriesPieChart = ({ pieData }: { pieData: CategoriesPieResponse }) => {
  const totalSpent = pieData.categories.reduce((sum, c) => sum + c.value, 0);

  return (
    <Section>
      <SubHeader>Spending by Category ({formatMoney(totalSpent, "EUR")})</SubHeader>
      <DonutChart
        data={pieData.categories.map(({ category, subcategory, value }) => ({
          name: subcategory ? `${category} - ${subcategory}` : category,
          amount: value,
          share: (value / totalSpent) * 100,
          color: getCategoryColor(category),
        }))}
        currency="EUR"
      />
    </Section>
  );
};

export default CategoriesPieChart;
