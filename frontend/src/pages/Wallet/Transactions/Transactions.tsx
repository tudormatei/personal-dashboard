import { useCallback, useEffect, useRef, useState } from "react";
import { SubHeader } from "../../../components/Typography/Headings";
import type { AlertData, DateRange } from "../../../types/types";
import Alert from "../../../components/Alert/Alert";
import type { operations } from "../../../types/api-routes";
import {
  DashboardGrid,
  Section,
} from "../../../components/Layout/Layout";
import {
  formatBank,
  formatDateTime,
  formatMoney,
} from "../../../utils/utils";
import PhoneList from "../../../components/PhoneList/PhoneList";
import Table from "../../../components/Table/Table";
import { useIsPhone } from "../../../hooks/useIsPhone";
import Input from "../../../components/Input/Input";
import Button from "../../../components/Button/Button";
import Select from "../../../components/Select/Select";
import { colors } from "../../../constants/styling";
import Loader from "../../../components/Loader/Loader";
import Toast from "../../../components/Toast/Toast";
import {
  getCategoryNames,
  getSubcategoryNames,
  requestBank,
  type CategoriesData,
  type Category,
  type CategoryWord,
} from "../Categories/api";
import CategoryDialog from "./CategoryDialog";
import {
  CategoryButton,
  Pagination,
  SubcategoryCell,
} from "./Transactions.styled";

type TransactionsResponse =
  operations["get_transactions_api_bank_transactions_get"]["responses"][200]["content"]["application/json"];

type BanksResponse =
  operations["get_available_api_bank__get"]["responses"][200]["content"]["application/json"];

type Transaction = NonNullable<TransactionsResponse>["transactions"][number];

type TransactionsProps = {
  range: DateRange;
  onCategoryChange: () => void;
};

const SEARCH_DEBOUNCE_MS = 300;

const Transactions = ({ range, onCategoryChange }: TransactionsProps) => {
  const isPhone = useIsPhone();

  const [loading, setLoading] = useState(false);
  const [alert, setAlert] = useState<AlertData | null>(null);

  const [walletData, setWalletData] = useState<TransactionsResponse>(null);
  const [availableBanks, setAvailableBanks] = useState<string[]>();
  const [categories, setCategories] = useState<Category[]>([]);
  const [changing, setChanging] = useState<Transaction | null>(null);
  const [toast, setToast] = useState<AlertData | null>(null);

  const [descriptionInput, setDescriptionInput] = useState("");
  const [descriptionFilter, setDescriptionFilter] = useState("");
  const [sourceBankFilter, setSourceBankFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [subcategoryFilter, setSubcategoryFilter] = useState("");
  const [sortOrder, setSortOrder] = useState("desc");
  const [page, setPage] = useState(1);
  const latestRequest = useRef(0);

  useEffect(() => {
    const timeout = setTimeout(
      () => setDescriptionFilter(descriptionInput),
      SEARCH_DEBOUNCE_MS,
    );
    return () => clearTimeout(timeout);
  }, [descriptionInput]);

  useEffect(() => {
    const fetchBanks = async () => {
      setAlert(null);
      try {
        const res = await fetch("/api/bank/");
        if (!res.ok) throw new Error();
        const data = (await res.json()) as BanksResponse;
        setAvailableBanks(data.banks);
      } catch {
        setAlert({ text: "Failed to load banks", type: "error" });
      }
    };

    const fetchCategories = async () => {
      const { data, error } = await requestBank<CategoriesData>(
        "categories",
        "Failed to load categories",
      );
      if (data) setCategories(data.categories);
      else setAlert({ text: error, type: "error" });
    };

    fetchCategories();
    fetchBanks();
  }, []);

  const fetchWallet = useCallback(
    async (pageNumber = 1, keepShown = false) => {
      const requestId = ++latestRequest.current;
      setAlert(null);
      if (!keepShown) {
        setLoading(true);
        setWalletData(null);
      }

      const params = new URLSearchParams({
        start_date: range.start,
        end_date: range.end,
      });
      if (descriptionFilter) params.set("description", descriptionFilter);
      if (sourceBankFilter) params.set("bank", sourceBankFilter);
      if (categoryFilter) params.set("category", categoryFilter);
      if (subcategoryFilter) params.set("subcategory", subcategoryFilter);
      params.set("order", sortOrder);
      params.set("page", pageNumber.toString());

      try {
        const res = await fetch(`/api/bank/transactions?${params.toString()}`);
        if (!res.ok) throw new Error("Failed to fetch transactions");

        const json = (await res.json()) as TransactionsResponse;
        if (requestId !== latestRequest.current) return;

        if (!json || json.transactions.length === 0) {
          setWalletData(null);
          setAlert({ text: "No transactions found for this period", type: "info" });
          return;
        }

        setWalletData(json);
        setPage(pageNumber);
      } catch {
        if (requestId !== latestRequest.current) return;

        setAlert({ text: "Failed to load transactions", type: "error" });
        setWalletData(null);
      } finally {
        if (requestId === latestRequest.current) setLoading(false);
      }
    },
    [
      range,
      descriptionFilter,
      sourceBankFilter,
      sortOrder,
      categoryFilter,
      subcategoryFilter,
    ],
  );

  useEffect(() => {
    fetchWallet();
  }, [fetchWallet]);

  const handleCategorySaved = (
    data: CategoriesData,
    { word, category, subcategory }: CategoryWord,
  ) => {
    setCategories(data.categories);
    setChanging(null);
    setToast({
      text: `${word} moved to ${category}, ${subcategory}`,
      type: "success",
    });
    void fetchWallet(categoryFilter ? 1 : page, true);
    onCategoryChange();
  };

  return (
    <Section>
      <Toast toast={toast} setToast={setToast} />
      {changing && (
        <CategoryDialog
          description={changing.description}
          suggestedWord={changing.suggested_word}
          category={changing.category ?? ""}
          subcategory={changing.subcategory ?? ""}
          categories={categories}
          onSaved={handleCategorySaved}
          onClose={() => setChanging(null)}
        />
      )}

      <SubHeader>Transactions</SubHeader>
      <DashboardGrid>
        <Select
          label="Bank"
          value={sourceBankFilter}
          onChange={(val) => setSourceBankFilter(val ?? "")}
          options={[
            { label: "All Banks", value: "" },
            ...(availableBanks?.map((bank) => ({
              label: formatBank(bank),
              value: bank,
            })) || []),
          ]}
        />
        <Select
          label="Category"
          value={categoryFilter}
          onChange={(val) => {
            setCategoryFilter(val ?? "");
            setSubcategoryFilter("");
          }}
          options={[
            { label: "All Categories", value: "" },
            ...[...getCategoryNames(categories), "Other"].map((name) => ({
              label: name,
              value: name,
            })),
          ]}
        />
        <Select
          label="Subcategory"
          value={subcategoryFilter}
          onChange={(val) => setSubcategoryFilter(val ?? "")}
          disabled={categoryFilter === "" || categoryFilter === "Other"}
          options={[
            { label: "All Subcategories", value: "" },
            ...getSubcategoryNames(categories, categoryFilter).map((name) => ({
              label: name,
              value: name,
            })),
          ]}
        />

        <Input
          aria-label="Search description"
          placeholder="Search description..."
          value={descriptionInput}
          onChange={(e) => setDescriptionInput(e.target.value)}
        />
        <Select
          label="Order"
          value={sortOrder}
          onChange={(val) => setSortOrder(val ?? "desc")}
          options={[
            { label: "Newest First", value: "desc" },
            { label: "Oldest First", value: "asc" },
          ]}
        />
      </DashboardGrid>

      {loading && <Loader text="Loading transactions..." />}
      {alert && <Alert {...alert} />}

      {walletData?.transactions && (
        <>
          {isPhone ? (
            <PhoneList
              empty="No transactions found for this period"
              scrollable
              items={walletData.transactions.map((tx) => ({
                key: tx.id,
                title: tx.description || tx.type || "-",
                subtitle: `${formatDateTime(tx.date)}, ${tx.category}`,
                value: (
                  <span
                    style={{
                      color:
                        tx.amount >= 0
                          ? colors.charts.profit
                          : colors.charts.loss,
                    }}
                  >
                    {formatMoney(tx.amount, "EUR")}
                  </span>
                ),
                details: [
                  ["Description", tx.description || "-"],
                  ["Type", tx.type || "-"],
                  ["Subcategory", tx.subcategory || "-"],
                  [
                    "Balance",
                    tx.balance !== null ? formatMoney(tx.balance, "EUR") : "-",
                  ],
                  [
                    "Total Balance",
                    tx.unified_balance !== null
                      ? formatMoney(tx.unified_balance, "EUR")
                      : "-",
                  ],
                  ["Bank", formatBank(tx.source_bank)],
                  [
                    "Category",
                    <Button
                      key="category"
                      variant="quiet"
                      size="small"
                      aria-label={`Change category ${tx.category}`}
                      onClick={() => setChanging(tx)}
                    >
                      Edit
                    </Button>,
                  ],
                ],
              }))}
            />
          ) : (
            <Table
              empty="No transactions found for this period"
              headers={[
                { label: "No.", className: "number widest" },
                "Date",
                { label: "Type", className: "wider" },
                { label: "Amount (EUR)", className: "number" },
                { label: "Balance (EUR)", className: "number widest" },
                { label: "Total Balance (EUR)", className: "number wider" },
                "Category",
                { label: "Subcategory", className: "widest" },
                { label: "Description", className: "truncate" },
                "Bank",
              ]}
              scrollable
            >
              {walletData.transactions.map((tx, i) => (
                <tr key={i}>
                  <td className="number widest">
                    {i + 1 + (page - 1) * walletData.pagination.page_size}
                  </td>
                  <td>{formatDateTime(tx.date)}</td>
                  <td className="wider">{tx.type ?? "-"}</td>
                  <td
                    className="number"
                    style={{
                      color:
                        tx.amount >= 0
                          ? colors.charts.profit
                          : colors.charts.loss,
                    }}
                  >
                    {formatMoney(tx.amount)}
                  </td>
                  <td className="number widest">
                    {tx.balance !== null ? formatMoney(tx.balance) : "-"}
                  </td>
                  <td className="number wider">
                    {tx.unified_balance !== null
                      ? formatMoney(tx.unified_balance)
                      : "-"}
                  </td>
                  <td>
                    {tx.category && (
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
                  <td className="widest">
                    {tx.subcategory ? (
                      <SubcategoryCell>{tx.subcategory}</SubcategoryCell>
                    ) : (
                      tx.type && <SubcategoryCell>{tx.type}</SubcategoryCell>
                    )}
                  </td>
                  <td className="truncate" title={tx.description || ""}>
                    {tx.description}
                  </td>
                  <td>{formatBank(tx.source_bank)}</td>
                </tr>
              ))}
            </Table>
          )}
          <Pagination>
            <Button
              variant="quiet"
              size="small"
              disabled={page <= 1}
              onClick={() => fetchWallet(page - 1)}
            >
              Previous
            </Button>
            <span>
              Page {page} of {walletData.pagination.total_pages}
            </span>
            <Button
              variant="quiet"
              size="small"
              disabled={page >= walletData.pagination.total_pages}
              onClick={() => fetchWallet(page + 1)}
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
