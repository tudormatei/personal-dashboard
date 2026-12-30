import { useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import Button from "../../../../components/Button/Button";
import ChartTooltip from "../../../../components/ChartTooltip/ChartTooltip";
import Dialog from "../../../../components/Dialog/Dialog";
import { Actions, Section } from "../../../../components/Layout/Layout";
import ShowMore from "../../../../components/ShowMore/ShowMore";
import Table from "../../../../components/Table/Table";
import { SubHeader } from "../../../../components/Typography/Headings";
import { chartStyles, colors } from "../../../../constants/styling";
import { useChartStyles } from "../../../../hooks/useChartStyles";
import type { components } from "../../../../types/api-routes";
import { formatDate, formatMoney } from "../../../../utils/utils";
import { CategoryCell } from "../../Transactions/Transactions.styled";

type RecurringResponse = components["schemas"]["RecurringResponse"];

type RecurringTransaction = components["schemas"]["RecurringTransaction"];

const PAGE_SIZE = 10;

const PaymentsChart = ({
  occurrences,
}: Pick<RecurringTransaction, "occurrences">) => {
  const chart = useChartStyles();
  const payments = occurrences.map(({ date, amount }) => ({
    date,
    amount: Math.abs(amount ?? 0),
  }));

  return (
    <ResponsiveContainer width="100%" height={chartStyles.height}>
      <LineChart data={payments} margin={chart.margin}>
        <CartesianGrid {...chartStyles.grid} />
        <XAxis {...chart.dateAxis(payments)} />
        <YAxis {...chart.yAxis("Amount (EUR)")} />
        <Tooltip
          {...chart.tooltip}
          content={
            <ChartTooltip
              formatValue={(value) => formatMoney(value, "EUR")}
              formatLabel={formatDate}
            />
          }
        />
        <Line
          {...chart.line}
          dataKey="amount"
          stroke={colors.accent}
          name="Amount"
        />
      </LineChart>
    </ResponsiveContainer>
  );
};

const RecurringTransactions = ({
  recurring,
  empty,
  loading,
}: {
  recurring: RecurringResponse;
  empty: string;
  loading: boolean;
}) => {
  const [shown, setShown] = useState<RecurringTransaction | null>(null);
  const [visible, setVisible] = useState(PAGE_SIZE);

  const payments = recurring.recurring.flatMap(({ category, transactions }) =>
    transactions.map((transaction) => ({ category, transaction })),
  );

  return (
    <Section aria-busy={loading}>
      <SubHeader>Recurring Transactions</SubHeader>

      {shown && (
        <Dialog
          title={shown.name}
          maxWidth={640}
          onClose={() => setShown(null)}
        >
          <PaymentsChart occurrences={shown.occurrences} />
          <Actions>
            <Button variant="quiet" onClick={() => setShown(null)}>
              Close
            </Button>
          </Actions>
        </Dialog>
      )}

      <Table
        empty={empty}
        headers={[
          { label: "Description", className: "truncate" },
          { label: "Category", className: "wide" },
          { label: "Frequency", className: "wide" },
          { label: "Payments", className: "number wide" },
          { label: "Average (EUR)", className: "number" },
          { label: "Details", className: "action", hidden: true },
        ]}
      >
        {payments.slice(0, visible).map(({ category, transaction }) => (
          <tr key={`${transaction.description}-${transaction.start_date}`}>
            <td className="truncate" title={transaction.description}>
              {transaction.name}
            </td>
            <td className="wide">
              <CategoryCell category={category}>{category}</CategoryCell>
            </td>
            <td className="wide">{transaction.frequency || "-"}</td>
            <td className="number wide">{transaction.occurrences.length}</td>
            <td
              className="number"
              style={{
                color:
                  transaction.avg_amount > 0
                    ? colors.charts.profit
                    : colors.charts.loss,
              }}
            >
              {formatMoney(transaction.avg_amount)}
            </td>
            <td className="action">
              <Button
                variant="quiet"
                size="small"
                aria-label={`Details of ${transaction.name}`}
                onClick={() => setShown(transaction)}
              >
                Details
              </Button>
            </td>
          </tr>
        ))}
      </Table>

      <ShowMore
        remaining={payments.length - visible}
        onClick={() => setVisible(visible + 2 * PAGE_SIZE)}
      />
    </Section>
  );
};

export default RecurringTransactions;
