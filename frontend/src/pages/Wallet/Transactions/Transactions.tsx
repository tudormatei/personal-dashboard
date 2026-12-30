import { useState, type ReactNode } from "react";
import { SubHeader } from "../../../components/Typography/Headings";
import type { AlertData } from "../../../types/types";
import Alert from "../../../components/Alert/Alert";
import type { components } from "../../../types/api-routes";
import { Section, SectionHeader } from "../../../components/Layout/Layout";
import { formatBank, formatDate, formatMoney } from "../../../utils/utils";
import PhoneList from "../../../components/PhoneList/PhoneList";
import Table from "../../../components/Table/Table";
import { useIsPhone } from "../../../hooks/useIsPhone";
import Button from "../../../components/Button/Button";
import Select from "../../../components/Select/Select";
import { colors } from "../../../constants/styling";
import Loader from "../../../components/Loader/Loader";
import Toast from "../../../components/Toast/Toast";
import {
  OWN_TRANSFERS,
  type CategoriesData,
  type Category,
  type CategoryWord,
} from "../Categories/api";
import { formatEmpty, toParams, type WalletQuery } from "../query";
import { useBankData } from "../useBankData";
import CategoryDialog from "./CategoryDialog";
import { getDetails, getName, type Transaction } from "./transaction";
import TransactionDialog from "./TransactionDialog";
import {
  CategoryButton,
  CategoryCell,
  Pagination,
  SubcategoryCell,
} from "./Transactions.styled";

type TransactionsData = components["schemas"]["TransactionsResponse"];

type TransactionsProps = {
  query: WalletQuery;
  categories: Category[];
  onCategoryChange: () => void;
};

const getAmountColor = (amount: number) =>
  amount >= 0 ? colors.charts.profit : colors.charts.loss;

const Transactions = ({
  query,
  categories,
  onCategoryChange,
}: TransactionsProps) => {
  const isPhone = useIsPhone();

  const [changing, setChanging] = useState<Transaction | null>(null);
  const [shown, setShown] = useState<Transaction | null>(null);
  const [toast, setToast] = useState<AlertData | null>(null);
  const [sortOrder, setSortOrder] = useState("desc");
  const [selected, setSelected] = useState({ list: "", page: 1 });

  const params = toParams(query);
  params.set("order", sortOrder);
  const list = params.toString();
  params.set("page", `${selected.list === list ? selected.page : 1}`);

  const { data, error, loading } = useBankData<TransactionsData>(
    `transactions?${params.toString()}`,
    "Failed to load transactions",
    query.version,
  );
  const { page, page_size, total_pages } = data?.pagination ?? {
    page: 1,
    page_size: 0,
    total_pages: 1,
  };

  const handleCategorySaved = (
    _: CategoriesData,
    { word, category, subcategory }: CategoryWord,
  ) => {
    setChanging(null);
    setToast({
      text: `${word} moved to ${category}, ${subcategory}`,
      type: "success",
    });
    if (query.filters.category) setSelected({ list, page: 1 });
    onCategoryChange();
  };

  const getCategoryDetail = (tx: Transaction): [string, ReactNode] => [
    "Change Category",
    <Button
      key="category"
      variant="quiet"
      size="small"
      aria-label={`Change category ${tx.category}`}
      onClick={() => setChanging(tx)}
    >
      Edit
    </Button>,
  ];

  return (
    <Section aria-busy={loading}>
      <Toast toast={toast} setToast={setToast} />
      {changing && (
        <CategoryDialog
          description={changing.description}
          suggestedWord={changing.name}
          category={changing.category ?? ""}
          subcategory={changing.subcategory ?? ""}
          categories={categories}
          onSaved={handleCategorySaved}
          onClose={() => setChanging(null)}
        />
      )}
      {shown && (
        <TransactionDialog transaction={shown} onClose={() => setShown(null)} />
      )}

      <SectionHeader>
        <SubHeader>Transactions</SubHeader>
        <Select
          label="Order"
          value={sortOrder}
          onChange={(order) => setSortOrder(order ?? "desc")}
          options={[
            { label: "Newest First", value: "desc" },
            { label: "Oldest First", value: "asc" },
          ]}
        />
      </SectionHeader>

      {loading && !data && <Loader text="Loading transactions..." />}
      {error && <Alert text={error} type="error" />}
      {!loading && !error && !data && (
        <Alert text={formatEmpty("transactions", query.filters)} type="info" />
      )}

      {data && (
        <>
          {isPhone ? (
            <PhoneList
              empty="No transactions found for this period"
              scrollable
              items={data.transactions.map((tx) => ({
                key: tx.id,
                title: getName(tx),
                subtitle: `${formatDate(tx.date)}, ${tx.category}`,
                value: (
                  <span style={{ color: getAmountColor(tx.amount) }}>
                    {formatMoney(tx.amount, "EUR")}
                  </span>
                ),
                details: [
                  ...getDetails(tx),
                  ...(tx.category === OWN_TRANSFERS
                    ? []
                    : [getCategoryDetail(tx)]),
                ],
              }))}
            />
          ) : (
            <Table
              empty="No transactions found for this period"
              headers={[
                { label: "No.", className: "number widest" },
                "Date",
                { label: "Description", className: "truncate" },
                "Category",
                { label: "Subcategory", className: "wider" },
                { label: "Bank", className: "wider" },
                { label: "Amount (EUR)", className: "number" },
                { label: "Total Balance (EUR)", className: "number widest" },
                { label: "Details", className: "action", hidden: true },
              ]}
              scrollable
            >
              {data.transactions.map((tx, i) => (
                <tr key={tx.id}>
                  <td className="number widest">
                    {i + 1 + (page - 1) * page_size}
                  </td>
                  <td>{formatDate(tx.date)}</td>
                  <td className="truncate" title={tx.description}>
                    {getName(tx)}
                  </td>
                  <td>
                    {tx.category === OWN_TRANSFERS && (
                      <CategoryCell category={OWN_TRANSFERS}>
                        {OWN_TRANSFERS}
                      </CategoryCell>
                    )}
                    {tx.category && tx.category !== OWN_TRANSFERS && (
                      <CategoryButton
                        type="button"
                        category={tx.category}
                        aria-label={`Change category ${tx.category}`}
                        title="Change category"
                        onClick={() => setChanging(tx)}
                      >
                        {tx.category}
                      </CategoryButton>
                    )}
                  </td>
                  <td className="wider">
                    {tx.subcategory ? (
                      <SubcategoryCell>{tx.subcategory}</SubcategoryCell>
                    ) : (
                      "-"
                    )}
                  </td>
                  <td className="wider">{formatBank(tx.source_bank)}</td>
                  <td
                    className="number"
                    style={{ color: getAmountColor(tx.amount) }}
                  >
                    {formatMoney(tx.amount)}
                  </td>
                  <td className="number widest">
                    {tx.unified_balance == null
                      ? "-"
                      : formatMoney(tx.unified_balance)}
                  </td>
                  <td className="action">
                    <Button
                      variant="quiet"
                      size="small"
                      aria-label={`Details of ${getName(tx)}`}
                      onClick={() => setShown(tx)}
                    >
                      Details
                    </Button>
                  </td>
                </tr>
              ))}
            </Table>
          )}
          <Pagination>
            <Button
              variant="quiet"
              size="small"
              disabled={loading || page <= 1}
              onClick={() => setSelected({ list, page: page - 1 })}
            >
              Previous
            </Button>
            <span>
              Page {page} of {total_pages}
            </span>
            <Button
              variant="quiet"
              size="small"
              disabled={loading || page >= total_pages}
              onClick={() => setSelected({ list, page: page + 1 })}
            >
              Next
            </Button>
          </Pagination>
        </>
      )}
    </Section>
  );
};

export default Transactions;
