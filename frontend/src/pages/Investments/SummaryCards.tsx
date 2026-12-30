import Card from "../../components/Card/Card";
import { DashboardGrid, Section } from "../../components/Layout/Layout";
import { SubHeader } from "../../components/Typography/Headings";
import type { components } from "../../types/api-routes";
import { formatDate, formatMoney, formatNumber } from "../../utils/utils";

type SummaryCardsProps = {
  summary: components["schemas"]["PortfolioSummary"];
  currency: string;
  fromDate: string;
  toDate: string;
};

const SummaryCards = ({
  summary,
  currency,
  fromDate,
  toDate,
}: SummaryCardsProps) => (
  <>
    <Section>
      <SubHeader>Summary</SubHeader>
      <DashboardGrid>
        <Card
          title="Total P/L"
          value={formatMoney(summary.profitLoss, currency)}
        />
        <Card title="Total Value" value={formatMoney(summary.value, currency)} />
        {summary.returnPercent !== null && (
          <Card
            title="Total % Return"
            value={`${formatNumber(summary.returnPercent)}%`}
          />
        )}
        <Card title="Cash" value={formatMoney(summary.cash, currency)} />
      </DashboardGrid>
    </Section>

    <Section>
      <SubHeader>
        Period Summary ({formatDate(fromDate)} - {formatDate(toDate)})
      </SubHeader>
      <DashboardGrid>
        <Card
          title="Period % Growth"
          value={`${formatNumber(summary.growthPercent)}%`}
        />
        <Card
          title="Period Value Growth"
          value={formatMoney(summary.valueGrowth, currency)}
        />
        <Card
          title="Period Deposits"
          value={formatMoney(summary.deposits, currency)}
        />
        <Card
          title="Period Withdrawals"
          value={formatMoney(summary.withdrawals, currency)}
        />
      </DashboardGrid>
    </Section>
  </>
);

export default SummaryCards;
