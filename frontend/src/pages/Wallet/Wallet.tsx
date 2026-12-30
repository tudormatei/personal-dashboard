import { useCallback, useState } from "react";
import Alert from "../../components/Alert/Alert";
import FilterBar from "../../components/FilterBar/FilterBar";
import Loader from "../../components/Loader/Loader";
import { HiddenH1 } from "../../components/Typography/Headings";
import type { components } from "../../types/api-routes";
import type { DateRange } from "../../types/types";
import Analytics from "./Analytics/Analytics";
import type { CategoriesData } from "./Categories/api";
import Filters from "./Filters";
import { NO_FILTERS, type WalletFilters } from "./query";
import Summary from "./Summary";
import Transactions from "./Transactions/Transactions";
import { useBankData } from "./useBankData";
import WalletView from "./WalletView";

type BanksData = components["schemas"]["BanksResponse"];

const Wallet = () => {
  const [range, setRange] = useState<DateRange | null>(null);
  const [filters, setFilters] = useState(NO_FILTERS);
  const [version, setVersion] = useState(0);

  const banks = useBankData<BanksData>("", "Failed to load banks");
  const categories = useBankData<CategoriesData>(
    "categories",
    "Failed to load categories",
    version,
  );

  const changeFilters = useCallback(
    (changed: Partial<WalletFilters>) =>
      setFilters((current) => ({ ...current, ...changed })),
    [],
  );

  const query = range && { range, filters, version };
  const categoryList = categories.data?.categories ?? [];

  return (
    <>
      <HiddenH1>Wallet</HiddenH1>

      <FilterBar
        source="Wallet"
        defaultRange="all"
        onFilter={(start, end) => setRange({ start, end })}
      >
        <WalletView value="/wallet" />
      </FilterBar>

      {!query && <Loader text="Loading wallet data..." />}

      {query && (
        <>
          <Filters
            filters={filters}
            banks={banks.data?.banks ?? []}
            categories={categoryList}
            onChange={changeFilters}
          />
          {banks.error && <Alert text={banks.error} type="error" />}
          {categories.error && <Alert text={categories.error} type="error" />}

          <Summary query={query} />
          <Transactions
            query={query}
            categories={categoryList}
            onCategoryChange={() => setVersion((current) => current + 1)}
          />
          <Analytics query={query} />
        </>
      )}
    </>
  );
};

export default Wallet;
