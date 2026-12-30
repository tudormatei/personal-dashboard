import type { components } from "../../../types/api-routes";
import { formatBank, formatDateTime, formatMoney } from "../../../utils/utils";

export type Transaction = components["schemas"]["Transaction"];

const formatBalance = (balance: number | null | undefined) =>
  balance == null ? "-" : formatMoney(balance, "EUR");

export const getName = ({ name, type }: Transaction) => name || type || "-";

export const getDetails = (tx: Transaction): [string, string][] => [
  ["Date", formatDateTime(tx.date)],
  ["Type", tx.type || "-"],
  ["Amount", formatMoney(tx.amount, "EUR")],
  ["Balance", formatBalance(tx.balance)],
  ["Total Balance", formatBalance(tx.unified_balance)],
  ["Bank", formatBank(tx.source_bank)],
  ["Category", tx.category || "-"],
  ["Subcategory", tx.subcategory || "-"],
  ["Description", tx.description || "-"],
];
