import type { components } from "../../../types/api-routes";

export type CategoriesData = components["schemas"]["CategoriesResponse"];
export type Category = components["schemas"]["Category"];
export type CategoryValues = components["schemas"]["CategoryRequest"];
export type CategoryWord = components["schemas"]["CategoryWordRequest"];
export type IgnoredData = components["schemas"]["IgnoredPhrases"];

export type WordMatches = components["schemas"]["WordMatches"];
export type UncategorizedData = components["schemas"]["UncategorizedResponse"];

export const OWN_TRANSFERS = "Own Transfers";

type Result<T> = { data: T; error: null } | { data: null; error: string };

export const requestBank = async <T>(
  path: string,
  failure: string,
  method = "GET",
  payload?: object,
): Promise<Result<T>> => {
  try {
    const response = await fetch(`/api/bank/${path}`, {
      method,
      headers: { "Content-Type": "application/json" },
      body: payload && JSON.stringify(payload),
    });

    if (!response.ok) {
      const { detail } = (await response.json()) as { detail: unknown };
      return {
        data: null,
        error: typeof detail === "string" ? detail : failure,
      };
    }

    return { data: (await response.json()) as T, error: null };
  } catch {
    return { data: null, error: failure };
  }
};

export const countMatches = (word: string) =>
  requestBank<WordMatches>(
    `category-words?${new URLSearchParams({ word })}`,
    "Failed to count transactions",
  );

export const getCategoryNames = (categories: Category[]) => [
  ...new Set(categories.map(({ category }) => category)),
];

export const getSubcategoryNames = (categories: Category[], name: string) =>
  categories
    .filter(({ category }) => category === name)
    .map(({ subcategory }) => subcategory);

const toSearchText = (text: string) =>
  text.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase();

export const findWordError = (word: string, description: string) =>
  findInvalidWord([word]) ??
  (toSearchText(description).includes(toSearchText(word.replaceAll('"', "")))
    ? null
    : `"${word}" is not in this transaction`);

export const cleanWords = (words: string[]) =>
  words.map((word) => word.trim()).filter(Boolean);

export const findInvalidWord = (words: string[]) => {
  const invalid = words.find(
    (word) => word.length > 100 || !/[\p{L}\p{N}_].*[\p{L}\p{N}_]/u.test(word),
  );
  return invalid === undefined
    ? null
    : `"${invalid}" must have 2 to 100 characters`;
};
