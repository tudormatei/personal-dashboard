import { useEffect, useState } from "react";

import Input from "../../components/Input/Input";
import { DashboardGrid } from "../../components/Layout/Layout";
import Select from "../../components/Select/Select";
import { formatBank } from "../../utils/utils";
import {
  getCategoryNames,
  getSubcategoryNames,
  OWN_TRANSFERS,
  type Category,
} from "./Categories/api";
import type { WalletFilters } from "./query";

const SEARCH_DEBOUNCE_MS = 300;

type FiltersProps = {
  filters: WalletFilters;
  banks: string[];
  categories: Category[];
  onChange: (changed: Partial<WalletFilters>) => void;
};

const toOptions = (all: string, names: string[]) => [
  { label: all, value: "" },
  ...names.map((name) => ({ label: name, value: name })),
];

const Filters = ({ filters, banks, categories, onChange }: FiltersProps) => {
  const [search, setSearch] = useState(filters.description);
  const subcategories = getSubcategoryNames(categories, filters.category);

  useEffect(() => {
    if (search.trim() === filters.description) return;

    const timeout = setTimeout(
      () => onChange({ description: search.trim() }),
      SEARCH_DEBOUNCE_MS,
    );
    return () => clearTimeout(timeout);
  }, [search, filters.description, onChange]);

  return (
    <DashboardGrid>
      <Select
        label="Bank"
        value={filters.bank}
        onChange={(bank) => onChange({ bank: bank ?? "" })}
        options={[
          { label: "All Banks", value: "" },
          ...banks.map((bank) => ({ label: formatBank(bank), value: bank })),
        ]}
      />
      <Select
        label="Category"
        value={filters.category}
        onChange={(category) =>
          onChange({ category: category ?? "", subcategory: "" })
        }
        options={toOptions("All Categories", [
          ...getCategoryNames(categories),
          "Other",
          OWN_TRANSFERS,
        ])}
      />
      <Select
        label="Subcategory"
        value={filters.subcategory}
        onChange={(subcategory) => onChange({ subcategory: subcategory ?? "" })}
        disabled={subcategories.length === 0}
        options={toOptions("All Subcategories", subcategories)}
      />
      <Input
        aria-label="Search description"
        placeholder="Search description..."
        value={search}
        onChange={(event) => setSearch(event.target.value)}
      />
    </DashboardGrid>
  );
};

export default Filters;
