import Alert from "../../components/Alert/Alert";
import { Section, SplitGrid } from "../../components/Layout/Layout";
import Loader from "../../components/Loader/Loader";
import PhoneList from "../../components/PhoneList/PhoneList";
import Table from "../../components/Table/Table";
import { SubHeader } from "../../components/Typography/Headings";
import { colors } from "../../constants/styling";
import { useIsPhone } from "../../hooks/useIsPhone";
import type { components } from "../../types/api-routes";
import type { DateRange } from "../../types/types";
import { formatMoney, formatNumber } from "../../utils/utils";
import AllocationChart from "./AllocationChart";
import GrowthChart from "./GrowthChart";
import SummaryCards from "./SummaryCards";
import { useInvestments } from "./useInvestments";
import ValueChart from "./ValueChart";

type InvestmentsOverview = components["schemas"]["InvestmentsOverview"];

const BROKER_LINES = {
  ibkr: { key: "ibkr", name: "IBKR", color: colors.charts.secondary },
  xtb: { key: "xtb", name: "XTB", color: colors.charts.ma7 },
};

const TOTAL_LINE = {
  key: "total",
  name: "Total Value",
  color: colors.charts.primary,
};

const getColor = (amount: number) =>
  amount >= 0 ? colors.charts.profit : colors.charts.loss;

const Overview = ({ range }: { range: DateRange }) => {
  const isPhone = useIsPhone();
  const { data, loading, alert } = useInvestments<InvestmentsOverview>(
    "overview",
    range,
  );

  if (loading) return <Loader text="Loading investment data..." />;
  if (alert) return <Alert {...alert} />;
  if (!data) return null;

  const { currency, brokers, allocation } = data;

  return (
    <>
      <SummaryCards
        summary={data.summary}
        currency={currency}
        fromDate={data.fromDate}
        toDate={data.toDate}
      />

      <SplitGrid columns={allocation.length > 0 ? "2fr 1fr" : "1fr"}>
        <Section>
          <SubHeader>Brokers</SubHeader>
          {isPhone ? (
            <PhoneList
              empty="No brokers found for this period"
              items={brokers.map(({ broker, share, summary }) => ({
                key: broker,
                title: BROKER_LINES[broker].name,
                subtitle: `${formatNumber(share)}% of total`,
                value: formatMoney(summary.value, currency),
                note: (
                  <span style={{ color: getColor(summary.profitLoss) }}>
                    {formatMoney(summary.profitLoss, currency)}
                  </span>
                ),
                details: [
                  ["Cash", formatMoney(summary.cash, currency)],
                  ["P/L", formatMoney(summary.profitLoss, currency)],
                  ["Growth", formatMoney(summary.valueGrowth, currency)],
                  ["Growth (%)", `${formatNumber(summary.growthPercent)}%`],
                  ["Deposits", formatMoney(summary.deposits, currency)],
                  ["Withdrawals", formatMoney(summary.withdrawals, currency)],
                ],
              }))}
            />
          ) : (
            <Table
              empty="No brokers found for this period"
              headers={[
                "Broker",
                { label: `Value (${currency})`, className: "number" },
                { label: `Cash (${currency})`, className: "number" },
                { label: `P/L (${currency})`, className: "number" },
                { label: `Growth (${currency})`, className: "number wider" },
                { label: "Growth (%)", className: "number" },
                { label: "Share (%)", className: "number" },
              ]}
            >
              {brokers.map(({ broker, share, summary }) => (
                <tr key={broker}>
                  <td>{BROKER_LINES[broker].name}</td>
                  <td className="number">{formatMoney(summary.value)}</td>
                  <td className="number">{formatMoney(summary.cash)}</td>
                  <td
                    className="number"
                    style={{ color: getColor(summary.profitLoss) }}
                  >
                    {formatMoney(summary.profitLoss)}
                  </td>
                  <td
                    className="number wider"
                    style={{ color: getColor(summary.valueGrowth) }}
                  >
                    {formatMoney(summary.valueGrowth)}
                  </td>
                  <td className="number">
                    {formatNumber(summary.growthPercent)}
                  </td>
                  <td className="number">{formatNumber(share)}</td>
                </tr>
              ))}
            </Table>
          )}
        </Section>

        {allocation.length > 0 && (
          <AllocationChart
            holdings={allocation}
            summary={data.summary}
            currency={currency}
          />
        )}
      </SplitGrid>

      <GrowthChart series={data.timeWeightedReturn.series} />
      <ValueChart
        data={data.valueOverTime}
        lines={[TOTAL_LINE, ...brokers.map(({ broker }) => BROKER_LINES[broker])]}
        currency={currency}
      />
    </>
  );
};

export default Overview;
