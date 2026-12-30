import DonutChart from "../../../components/DonutChart/DonutChart";
import { Section } from "../../../components/Layout/Layout";
import { SubHeader } from "../../../components/Typography/Headings";
import type { components } from "../../../types/api-routes";
import { getCategoryColor } from "../../../utils/utils";

type CategoriesPieChartProps = {
  categories: components["schemas"]["CategoryBreakdown"][];
};

const CategoriesPieChart = ({ categories }: CategoriesPieChartProps) => (
  <Section>
    <SubHeader>
      Spending by {categories[0].subcategory ? "Subcategory" : "Category"}
    </SubHeader>
    <DonutChart
      data={categories.map(({ category, subcategory, value, percentage }) => ({
        name: subcategory ?? category,
        amount: value,
        share: percentage,
        color: subcategory ? undefined : getCategoryColor(category),
      }))}
      currency="EUR"
    />
  </Section>
);

export default CategoriesPieChart;
