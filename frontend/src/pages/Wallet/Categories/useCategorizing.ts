import { useCallback, useEffect, useRef, useState } from "react";

import {
  requestBank,
  type CategoriesData,
  type Category,
  type CategoryWord,
  type UncategorizedData,
} from "./api";

type Group = UncategorizedData["groups"][number];

type Step = {
  group: Group;
  saved?: CategoryWord;
  previousOwner?: Category;
};

type CategorizingOptions = {
  categories: Category[];
  onChange: (data: CategoriesData) => void;
  onClosedError: (error: string) => void;
};

const findOwner = (categories: Category[], word: string) =>
  categories.find(({ words }) =>
    words.some((owned) => owned.toLowerCase() === word.toLowerCase()),
  );

export const useCategorizing = ({
  categories,
  onChange,
  onClosedError,
}: CategorizingOptions) => {
  const [groups, setGroups] = useState<Group[] | null>(null);
  const [steps, setSteps] = useState<Step[]>([]);
  const [error, setError] = useState<string | null>(null);

  const latest = useRef(categories);
  const queue = useRef(Promise.resolve());
  const pending = useRef(0);
  const latestLoad = useRef(0);
  const open = useRef(true);

  const loadGroups = useCallback(async () => {
    const load = ++latestLoad.current;
    const result = await requestBank<UncategorizedData>(
      "uncategorized",
      "Failed to load transactions",
    );
    if (load !== latestLoad.current) return;

    if (result.error !== null) setError(result.error);
    else setGroups(result.data.groups);
  }, []);

  useEffect(() => {
    open.current = true;
    void loadGroups();
    return () => {
      open.current = false;
    };
  }, [loadGroups]);

  const handled = new Set(steps.map(({ group }) => group.word.toLowerCase()));
  const remaining = groups?.filter(
    ({ word }) => !handled.has(word.toLowerCase()),
  );

  const applyChange = (data: CategoriesData) => {
    latest.current = data.categories;
    onChange(data);
  };

  const refresh = () => {
    if (open.current && pending.current === 0) void loadGroups();
  };

  const reportError = (text: string) =>
    open.current ? setError(text) : onClosedError(text);

  const addStep = (step: Step) => {
    setSteps((previous) => [...previous, step]);
    setError(null);
  };

  const enqueue = (request: () => Promise<void>) => {
    pending.current += 1;
    latestLoad.current += 1;
    queue.current = queue.current.then(request).then(() => {
      pending.current -= 1;
      refresh();
    });
  };

  const save = (group: Group, saved: CategoryWord) => {
    const step: Step = { group, saved };
    addStep(step);

    enqueue(async () => {
      step.previousOwner = findOwner(latest.current, saved.word);
      const result = await requestBank<CategoriesData>(
        "category-words",
        `Failed to save ${saved.word}`,
        "PUT",
        saved,
      );
      if (result.error === null) {
        applyChange(result.data);
        return;
      }
      setSteps((previous) => previous.filter((other) => other !== step));
      reportError(result.error);
    });
  };

  const addSaved = (
    group: Group,
    data: CategoriesData,
    saved: CategoryWord,
  ) => {
    addStep({
      group,
      saved,
      previousOwner: findOwner(latest.current, saved.word),
    });
    applyChange(data);
    refresh();
  };

  const removeWord = async (step: Step, word: string) => {
    const owner = findOwner(latest.current, word);
    if (!owner) return;

    const failure = `Failed to undo ${word}`;
    const { previousOwner } = step;
    const result = previousOwner
      ? await requestBank<CategoriesData>("category-words", failure, "PUT", {
          word,
          category: previousOwner.category,
          subcategory: previousOwner.subcategory,
        })
      : await requestBank<CategoriesData>(
          `categories/${owner.id}`,
          failure,
          "PUT",
          {
            category: owner.category,
            subcategory: owner.subcategory,
            words: owner.words.filter(
              (owned) => owned.toLowerCase() !== word.toLowerCase(),
            ),
          },
        );

    if (result.error === null) applyChange(result.data);
    else reportError(result.error);
  };

  const undo = () => {
    const step = steps.at(-1);
    if (!step) return null;

    const { group, saved } = step;
    setSteps((previous) => previous.slice(0, -1));
    setGroups((previous) => [
      group,
      ...(previous ?? []).filter(({ word }) => word !== group.word),
    ]);
    setError(null);
    if (saved) enqueue(() => removeWord(step, saved.word));

    return saved && saved.word !== group.word ? saved.word : null;
  };

  return {
    loading: !groups && !error,
    current: remaining?.[0],
    left: remaining?.reduce(
      (sum, { transactions }) => sum + transactions.length,
      0,
    ),
    lastStep: steps.at(-1),
    hasSkipped: steps.some(({ saved }) => !saved),
    error,
    setError,
    save,
    addSaved,
    skip: (group: Group) => addStep({ group }),
    showSkipped: () =>
      setSteps((previous) => previous.filter(({ saved }) => saved)),
    undo,
  };
};
