import { useCallback, useEffect, useRef, useState } from "react";

import Alert from "../../../components/Alert/Alert";
import Button from "../../../components/Button/Button";
import Dialog from "../../../components/Dialog/Dialog";
import { Field } from "../../../components/EditForm/EditForm.styled";
import Input from "../../../components/Input/Input";
import { Actions } from "../../../components/Layout/Layout";
import Loader from "../../../components/Loader/Loader";
import Table from "../../../components/Table/Table";
import { colors } from "../../../constants/styling";
import { formatDate, formatMoney, formatNumber } from "../../../utils/utils";
import CategoryDialog from "../Transactions/CategoryDialog";
import { CategoryCell } from "../Transactions/Transactions.styled";
import {
  findWordError,
  getCategoryNames,
  requestBank,
  type CategoriesData,
  type Category,
  type CategoryWord,
  type UncategorizedData,
} from "./api";
import {
  CategoryChoices,
  ChoiceLabel,
  Choices,
  Examples,
  LastChoice,
} from "./Categories.styled";
import { useWordMatches } from "./useWordMatches";

type Group = UncategorizedData["groups"][number];

type Step = {
  group: Group;
  saved?: CategoryWord;
  previousOwner?: Category;
};

type CategorizeTransactionsProps = {
  categories: Category[];
  onChange: (data: CategoriesData) => void;
  onClose: () => void;
};

const EXAMPLES = 3;

const findOwner = (categories: Category[], word: string) =>
  categories.find(({ words }) =>
    words.some((owned) => owned.toLowerCase() === word.toLowerCase()),
  );

const describeStep = ({ group, saved }: Step) =>
  saved
    ? `${saved.word} moved to ${saved.subcategory}`
    : `${group.word} skipped`;

const CategorizeTransactions = ({
  categories,
  onChange,
  onClose,
}: CategorizeTransactionsProps) => {
  const [groups, setGroups] = useState<Group[] | null>(null);
  const [steps, setSteps] = useState<Step[]>([]);
  const [editedWord, setEditedWord] = useState<string | null>(null);
  const [adding, setAdding] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const examples = useRef<HTMLDivElement>(null);
  const latest = useRef(categories);
  const queue = useRef(Promise.resolve());
  const latestLoad = useRef(0);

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
    void loadGroups();
  }, [loadGroups]);

  const handled = new Set(steps.map(({ group }) => group.word.toLowerCase()));
  const remaining = groups?.filter(
    ({ word }) => !handled.has(word.toLowerCase()),
  );
  const current = remaining?.[0];
  const left = remaining?.reduce(
    (sum, { transactions }) => sum + transactions.length,
    0,
  );
  const lastStep = steps.at(-1);
  const word = editedWord ?? current?.word ?? "";
  const matches = useWordMatches(word, categories);

  const applyChange = (data: CategoriesData) => {
    latest.current = data.categories;
    onChange(data);
    void loadGroups();
  };

  const finishStep = (step: Step) => {
    setSteps((previous) => [...previous, step]);
    setEditedWord(null);
    setError(null);
    examples.current?.scrollIntoView({ block: "nearest" });
  };

  const enqueue = (request: () => Promise<void>) => {
    queue.current = queue.current.then(request);
  };

  const save = (category: string, subcategory: string) => {
    if (!current) return;

    const text = word.trim();
    const invalid = findWordError(text, current.transactions[0].description);
    if (invalid) {
      setError(invalid);
      return;
    }

    const step: Step = {
      group: current,
      saved: { word: text, category, subcategory },
    };
    finishStep(step);

    enqueue(async () => {
      step.previousOwner = findOwner(latest.current, text);
      const result = await requestBank<CategoriesData>(
        "category-words",
        `Failed to save ${text}`,
        "PUT",
        step.saved,
      );
      if (result.error === null) {
        applyChange(result.data);
        return;
      }
      setSteps((previous) => previous.filter((other) => other !== step));
      setError(result.error);
    });
  };

  const undo = () => {
    if (!lastStep) return;

    const { group, saved } = lastStep;
    setSteps((previous) => previous.slice(0, -1));
    setGroups((previous) => [
      group,
      ...(previous ?? []).filter(({ word }) => word !== group.word),
    ]);
    setEditedWord(saved && saved.word !== group.word ? saved.word : null);
    setError(null);
    if (!saved) return;

    enqueue(async () => {
      const { previousOwner } = lastStep;
      const owner = findOwner(latest.current, saved.word);
      if (!owner) return;

      const failure = `Failed to undo ${saved.word}`;
      const result = previousOwner
        ? await requestBank<CategoriesData>("category-words", failure, "PUT", {
            word: saved.word,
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
                (owned) => owned.toLowerCase() !== saved.word.toLowerCase(),
              ),
            },
          );
      if (result.error === null) applyChange(result.data);
      else setError(result.error);
    });
  };

  if (adding && current)
    return (
      <CategoryDialog
        description={current.transactions[0].description}
        suggestedWord={word}
        category=""
        subcategory=""
        categories={categories}
        onSaved={(data, saved) => {
          finishStep({
            group: current,
            saved,
            previousOwner: findOwner(latest.current, saved.word),
          });
          applyChange(data);
          setAdding(false);
        }}
        onClose={() => setAdding(false)}
      />
    );

  return (
    <Dialog
      title={
        left
          ? `Categorize Transactions (${formatNumber(left)} left)`
          : "Categorize Transactions"
      }
      maxWidth={640}
      onClose={onClose}
    >
      {!groups && !error && <Loader text="Loading transactions..." />}
      {error && <Alert text={error} type="error" />}
      {groups && !current && (
        <Alert
          text={
            steps.some(({ saved }) => !saved)
              ? "Only skipped transactions are left"
              : "No transactions without a category"
          }
          type="info"
        />
      )}

      {current && (
        <>
          <Examples ref={examples}>
            <Table
              empty="No transactions without a category"
              headers={[
                { label: "Date", className: "wide" },
                { label: "Description", className: "truncate" },
                { label: "Amount (EUR)", className: "number" },
              ]}
            >
              {current.transactions.slice(0, EXAMPLES).map((tx) => (
                <tr key={tx.id}>
                  <td className="wide">{formatDate(tx.date)}</td>
                  <td className="truncate" title={tx.description}>
                    {tx.description}
                  </td>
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
                </tr>
              ))}
            </Table>
          </Examples>

          <Field>
            <span>Words in the Description{matches}</span>
            <Input
              maxLength={100}
              value={word}
              onChange={(e) => {
                setEditedWord(e.target.value);
                setError(null);
              }}
            />
          </Field>

          <CategoryChoices>
            {getCategoryNames(categories).map((name) => (
              <CategoryChoice
                key={name}
                name={name}
                categories={categories}
                onChoose={save}
              />
            ))}
          </CategoryChoices>
        </>
      )}

      <Actions>
        {current && (
          <>
            <Button variant="quiet" onClick={() => setAdding(true)}>
              New Category
            </Button>
            <Button
              variant="quiet"
              onClick={() => finishStep({ group: current })}
            >
              Skip
            </Button>
          </>
        )}
        <Button variant="quiet" disabled={!lastStep} onClick={undo}>
          Undo
        </Button>
        <Button variant="quiet" onClick={onClose}>
          Close
        </Button>
        <LastChoice role="status">
          {lastStep && describeStep(lastStep)}
        </LastChoice>
      </Actions>
    </Dialog>
  );
};

type CategoryChoiceProps = {
  name: string;
  categories: Category[];
  onChoose: (category: string, subcategory: string) => void;
};

const CategoryChoice = ({ name, categories, onChoose }: CategoryChoiceProps) => (
  <>
    <ChoiceLabel>
      <CategoryCell category={name}>{name}</CategoryCell>
    </ChoiceLabel>
    <Choices>
      {categories
        .filter(({ category }) => category === name)
        .map(({ id, subcategory }) => (
          <Button
            key={id}
            variant="quiet"
            size="small"
            aria-label={`${name}, ${subcategory}`}
            onClick={() => onChoose(name, subcategory)}
          >
            {subcategory}
          </Button>
        ))}
    </Choices>
  </>
);

export default CategorizeTransactions;
