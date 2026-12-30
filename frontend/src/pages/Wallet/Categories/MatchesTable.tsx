import Table from "../../../components/Table/Table";
import { colors } from "../../../constants/styling";
import { formatDate, formatMoney } from "../../../utils/utils";
import { CategoryCell } from "../Transactions/Transactions.styled";
import type { UncategorizedData, WordMatches } from "./api";

type Transaction = UncategorizedData["groups"][number]["transactions"][number];

type MatchesTableProps = {
  transactions: Transaction[];
  matches: WordMatches | null;
};

const MatchesTable = ({ transactions, matches }: MatchesTableProps) => {
  const showCategory = matches !== null && matches.categorized > 0;
  const rows: (Transaction & { category?: string })[] =
    matches?.examples ?? transactions;

  return (
    <Table
      empty="No transactions with these words"
      headers={[
        { label: "Date", className: "wide" },
        { label: "Description", className: "truncate" },
        ...(showCategory ? [{ label: "Category", className: "wide" }] : []),
        { label: "Amount (EUR)", className: "number" },
      ]}
    >
      {rows.map((tx) => (
        <tr key={tx.id}>
          <td className="wide">{formatDate(tx.date)}</td>
          <td className="truncate" title={tx.description}>
            <span>{tx.description}</span>
          </td>
          {showCategory && (
            <td className="wide">
              <CategoryCell category={tx.category}>{tx.category}</CategoryCell>
            </td>
          )}
          <td
            className="number"
            style={{
              color: tx.amount >= 0 ? colors.charts.profit : colors.charts.loss,
            }}
          >
            {formatMoney(tx.amount)}
          </td>
        </tr>
      ))}
    </Table>
  );
};

export default MatchesTable;
