import { colors } from "../constants/styling";

const formatDay = (
  dateStr: string | undefined | null,
  options: Intl.DateTimeFormatOptions,
): string =>
  dateStr
    ? new Date(`${dateStr.slice(0, 10)}T00:00:00`).toLocaleDateString(
        "en-GB",
        options,
      )
    : "";

export const formatDate = (dateStr: string | undefined | null): string =>
  formatDay(dateStr, { day: "numeric", month: "short", year: "numeric" });

export const formatDateDayMonth = (
  dateStr: string | undefined | null,
): string => formatDay(dateStr, { day: "numeric", month: "short" });

export const formatDateMonthYear = (
  dateStr: string | undefined | null,
): string => formatDay(dateStr, { month: "short", year: "numeric" });

export const formatMonth = (month: string): string =>
  new Date(`${month.slice(0, 7)}-01T00:00:00`).toLocaleDateString("en-GB", {
    month: "long",
    year: "numeric",
  });

export const toInputDate = (d: Date): string => {
  const year = d.getFullYear();
  const month = `${d.getMonth() + 1}`.padStart(2, "0");
  const day = `${d.getDate()}`.padStart(2, "0");
  return `${year}-${month}-${day}`;
};

export const formatWeek = (firstDay: string): string => {
  const lastDay = new Date(`${firstDay.slice(0, 10)}T00:00:00`);
  lastDay.setDate(lastDay.getDate() + 6);

  return `${formatDate(firstDay)} - ${formatDate(toInputDate(lastDay))}`;
};

export const getIsoWeekStart = (isoWeek: string): string => {
  const [year, week] = isoWeek.split("-W").map(Number);
  const weekday = (new Date(year, 0, 4).getDay() + 6) % 7;

  return toInputDate(new Date(year, 0, 4 - weekday + (week - 1) * 7));
};

export const formatDateTime = (dateStr: string): string => {
  const time = dateStr.slice(11, 16);

  return time && time !== "00:00"
    ? `${formatDate(dateStr)} ${time}`
    : formatDate(dateStr);
};

const formatDecimal = (
  num: number | undefined | null,
  options: Intl.NumberFormatOptions,
): string =>
  (num ?? 0).toLocaleString("en-US", options).replace(/^-(?=[0.]+$)/, "");

export const formatNumber = (
  num: number | undefined | null,
  decimals = 2,
): string => formatDecimal(num, { maximumFractionDigits: decimals });

export const formatUnit = (
  num: number | undefined | null,
  unit: string,
  decimals = 2,
): string => (num == null ? "-" : `${formatNumber(num, decimals)} ${unit}`);

export const formatMoney = (
  num: number | undefined | null,
  currency?: string,
): string => {
  const amount = formatDecimal(num, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

  return currency ? `${amount} ${currency}` : amount;
};

export const formatAxisNumber = (num: number, compact: boolean): string => {
  if (!compact) return formatNumber(num);

  return num.toLocaleString("en-US", {
    notation: "compact",
    maximumFractionDigits: 1,
  });
};

export const formatTimestamp = (timestamp: number): string =>
  formatDate(new Date(timestamp).toISOString());

export const getMediaQuery = (media: string) => {
  return media.replace("@media ", "");
};

const bankNames: Record<string, string> = {
  ING_RON: "ING RON",
  ING_EUR: "ING EUR",
  REV_RON: "Revolut RON",
  REV_EUR: "Revolut EUR",
  REV_RON_DEPOSIT: "Revolut RON Savings",
  REV_EUR_DEPOSIT: "Revolut EUR Savings",
};

export const formatBank = (bank: string | undefined | null): string =>
  bank ? (bankNames[bank] ?? bank) : "-";

export const getTextColor = (background: string): string => {
  const [red, green, blue] = [1, 3, 5].map((start) =>
    parseInt(background.slice(start, start + 2), 16),
  );
  const brightness = (red * 299 + green * 587 + blue * 114) / 1000;

  return brightness > 100 ? colors.textBlack : colors.textPrimary;
};

export const getCategoryColor = (category: string): string => {
  const code = [...category].reduce(
    (sum, letter) => sum + letter.charCodeAt(0),
    0,
  );

  return (
    colors.categories[category] ??
    colors.newCategories[code % colors.newCategories.length]
  );
};
