import DonutChart, {
  type Slice,
} from "../../components/DonutChart/DonutChart";
import { Section } from "../../components/Layout/Layout";
import { SubHeader } from "../../components/Typography/Headings";
import { colors } from "../../constants/styling";
import type { components } from "../../types/api-routes";

type AllocationChartProps = {
  holdings: Slice[];
  summary: components["schemas"]["PortfolioSummary"];
  currency: string;
};

const AllocationChart = ({
  holdings,
  summary: { cash, value },
  currency,
}: AllocationChartProps) => (
  <Section>
    <SubHeader>Allocation</SubHeader>
    <DonutChart
      data={
        cash > 0
          ? [
              ...holdings,
              {
                name: "Cash",
                amount: cash,
                share: (cash / value) * 100,
                color: colors.textMuted,
              },
            ]
          : holdings
      }
      currency={currency}
    />
  </Section>
);

export default AllocationChart;
