import Alert from "../../../components/Alert/Alert";
import { SplitGrid } from "../../../components/Layout/Layout";
import Loader from "../../../components/Loader/Loader";
import type { components } from "../../../types/api-routes";
import { formatEmpty, toParams, type WalletQuery } from "../query";
import { useBankData } from "../useBankData";
import CategoriesPieChart from "./CategoriesPieChart";
import RecurringTransactions from "./RecurringTransactions/RecurringTransactions";
import TopCategories from "./TopCategories/TopCategories";

type SpendingData = components["schemas"]["CategoriesPieResponse"];
type RecurringData = components["schemas"]["RecurringResponse"];

const Analytics = ({ query }: { query: WalletQuery }) => {
  const params = toParams(query).toString();
  const spending = useBankData<SpendingData>(
    `categories-pie?${params}`,
    "Failed to load spending",
    query.version,
  );
  const recurring = useBankData<RecurringData>(
    `recurring?${params}`,
    "Failed to load recurring transactions",
    query.version,
  );

  const categories = spending.data?.categories ?? [];

  return (
    <>
      {spending.loading && !spending.data && (
        <Loader text="Loading spending..." />
      )}
      {spending.error && <Alert text={spending.error} type="error" />}
      {spending.data && categories.length === 0 && (
        <Alert text={formatEmpty("spending", query.filters)} type="info" />
      )}
      {categories.length > 0 && (
        <SplitGrid columns="1fr 1fr" aria-busy={spending.loading}>
          <TopCategories categories={categories} />
          <CategoriesPieChart categories={categories} />
        </SplitGrid>
      )}

      {recurring.error && <Alert text={recurring.error} type="error" />}
      {recurring.data && (
        <RecurringTransactions
          recurring={recurring.data}
          empty={formatEmpty("recurring transactions", query.filters)}
          loading={recurring.loading}
        />
      )}
    </>
  );
};

export default Analytics;
