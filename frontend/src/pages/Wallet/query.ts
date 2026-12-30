import type { DateRange } from "../../types/types";

export type WalletFilters = {
  bank: string;
  category: string;
  subcategory: string;
  description: string;
};

export type WalletQuery = {
  range: DateRange;
  filters: WalletFilters;
  version: number;
};

export const NO_FILTERS: WalletFilters = {
  bank: "",
  category: "",
  subcategory: "",
  description: "",
};

export const toParams = ({ range, filters }: WalletQuery) =>
  new URLSearchParams([
    ["start_date", range.start],
    ["end_date", range.end],
    ...Object.entries(filters).filter(([, value]) => value !== ""),
  ]);

export const formatEmpty = (
  items: string,
  { description, bank, category }: WalletFilters,
) =>
  description || bank || category
    ? `No ${items} found for these filters`
    : `No ${items} found for this period`;
