import { useEffect, useState } from "react";

import Alert from "../../../components/Alert/Alert";
import Button from "../../../components/Button/Button";
import Dialog from "../../../components/Dialog/Dialog";
import { Actions } from "../../../components/Layout/Layout";
import Loader from "../../../components/Loader/Loader";
import Table from "../../../components/Table/Table";
import { colors } from "../../../constants/styling";
import type { components } from "../../../types/api-routes";
import { formatDate, formatMoney } from "../../../utils/utils";
import CategoryDialog from "../Transactions/CategoryDialog";
import {
  requestBank,
  type CategoriesData,
  type Category,
  type CategoryWord,
} from "./api";

type TransactionsData = components["schemas"]["TransactionsResponse"] | null;
type Transaction = components["schemas"]["Transaction"];

type OtherTransactionsProps = {
  categories: Category[];
  onSaved: (data: CategoriesData, saved: CategoryWord) => void;
  onClose: () => void;
};

const OtherTransactions = ({
  categories,
  onSaved,
  onClose,
}: OtherTransactionsProps) => {
  const [transactions, setTransactions] = useState<Transaction[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [changing, setChanging] = useState<Transaction | null>(null);

  useEffect(() => {
    let active = true;

    const loadTransactions = async () => {
      const result = await requestBank<TransactionsData>(
        "transactions?category=Other&order=desc&page_size=200",
        "Failed to load transactions",
      );
      if (!active) return;

      setError(result.error);
      if (result.error === null)
        setTransactions(result.data?.transactions ?? []);
    };

    void loadTransactions();
    return () => {
      active = false;
    };
  }, [categories]);

  if (changing)
    return (
      <CategoryDialog
        description={changing.description}
        category=""
        subcategory=""
        categories={categories}
        onSaved={(data, saved) => {
          onSaved(data, saved);
          setChanging(null);
        }}
        onClose={() => setChanging(null)}
      />
    );

  return (
    <Dialog
      title="Transactions Without a Category"
      maxWidth={640}
      onClose={onClose}
    >
      {!transactions && !error && <Loader text="Loading transactions..." />}
      {error && <Alert text={error} type="error" />}

      {transactions && (
        <Table
          scrollable
          empty="No transactions without a category"
          headers={[
            { label: "Date", className: "wide" },
            { label: "Description", className: "truncate" },
            { label: "Amount (EUR)", className: "number" },
            { label: "Edit", className: "action", hidden: true },
          ]}
        >
          {transactions.map((tx) => (
            <tr key={tx.id}>
              <td className="wide">{formatDate(tx.date)}</td>
              <td className="truncate" title={tx.description}>
                {tx.description}
              </td>
              <td
                className="number"
                style={{
                  color:
                    tx.amount >= 0 ? colors.charts.profit : colors.charts.loss,
                }}
              >
                {formatMoney(tx.amount)}
              </td>
              <td className="action">
                <Button
                  variant="quiet"
                  size="small"
                  aria-label={`Change category of ${tx.description}`}
                  onClick={() => setChanging(tx)}
                >
                  Edit
                </Button>
              </td>
            </tr>
          ))}
        </Table>
      )}

      <Actions>
        <Button variant="quiet" onClick={onClose}>
          Close
        </Button>
      </Actions>
    </Dialog>
  );
};

export default OtherTransactions;
