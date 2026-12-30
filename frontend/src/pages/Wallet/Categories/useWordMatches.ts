import { useEffect, useState } from "react";

import {
  countMatches,
  findInvalidWord,
  type Category,
  type WordMatches,
} from "./api";

const COUNT_DEBOUNCE_MS = 300;

export const formatMatches = ({
  transactions,
  categorized,
}: Pick<WordMatches, "transactions" | "categorized">) => {
  const count = `${transactions} ${transactions === 1 ? "transaction" : "transactions"}`;
  return categorized > 0
    ? ` (${count}, ${categorized} already in a category)`
    : ` (${count})`;
};

type Counted = { text: string; matches: WordMatches };

export const useWordMatches = (word: string, categories: Category[]) => {
  const [counted, setCounted] = useState<Counted | null>(null);
  const text = word.trim();

  useEffect(() => {
    let active = true;

    const timeout = setTimeout(async () => {
      const result = findInvalidWord([text]) ? null : await countMatches(text);
      if (active)
        setCounted(result?.data ? { text, matches: result.data } : null);
    }, COUNT_DEBOUNCE_MS);

    return () => {
      active = false;
      clearTimeout(timeout);
    };
  }, [text, categories]);

  return counted?.text === text ? counted.matches : null;
};
