import { useRef, useState } from "react";

import Alert from "../../../components/Alert/Alert";
import Button from "../../../components/Button/Button";
import Dialog from "../../../components/Dialog/Dialog";
import { Field } from "../../../components/EditForm/EditForm.styled";
import Input from "../../../components/Input/Input";
import Loader from "../../../components/Loader/Loader";
import { useIsPhone } from "../../../hooks/useIsPhone";
import { formatNumber } from "../../../utils/utils";
import CategoryDialog from "../Transactions/CategoryDialog";
import { CategoryCell } from "../Transactions/Transactions.styled";
import {
  findWordError,
  getCategoryNames,
  type CategoriesData,
  type Category,
} from "./api";
import {
  CategoryChoices,
  CategoryDot,
  ChoiceLabel,
  Choices,
  LastChoice,
  Matches,
  StickyActions,
} from "./Categories.styled";
import MatchesTable from "./MatchesTable";
import { useCategorizing } from "./useCategorizing";
import { formatMatches, useWordMatches } from "./useWordMatches";

type CategorizeTransactionsProps = {
  categories: Category[];
  onChange: (data: CategoriesData) => void;
  onClosedError: (error: string) => void;
  onClose: () => void;
};

const CategorizeTransactions = ({
  categories,
  onChange,
  onClosedError,
  onClose,
}: CategorizeTransactionsProps) => {
  const {
    loading,
    current,
    left,
    lastStep,
    hasSkipped,
    error,
    setError,
    save,
    addSaved,
    skip,
    showSkipped,
    undo,
  } = useCategorizing({ categories, onChange, onClosedError });

  const isPhone = useIsPhone();
  const [editedWord, setEditedWord] = useState<string | null>(null);
  const [adding, setAdding] = useState(false);
  const top = useRef<HTMLDivElement>(null);

  const word = editedWord ?? current?.word ?? "";
  const matches = useWordMatches(word, categories);
  const count =
    matches ??
    (current && editedWord === null
      ? { transactions: current.transactions.length, categorized: 0 }
      : null);

  const showNext = () => {
    setEditedWord(null);
    top.current?.scrollTo({ top: 0 });
    top.current?.scrollIntoView({ block: "nearest" });
  };

  const choose = (category: string, subcategory: string) => {
    if (!current) return;

    const text = word.trim();
    const invalid = findWordError(text, current.transactions[0].description);
    if (invalid) {
      setError(invalid);
      return;
    }
    save(current, { word: text, category, subcategory });
    showNext();
  };

  if (adding && current)
    return (
      <CategoryDialog
        title="New Category"
        description={current.transactions[0].description}
        suggestedWord={word}
        category=""
        subcategory=""
        categories={categories}
        onSaved={(data, saved) => {
          addSaved(current, data, saved);
          setEditedWord(null);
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
      maxWidth={760}
      onClose={onClose}
    >
      {(loading || current) && (
        <>
          <Matches ref={top}>
            {current ? (
              <MatchesTable
                transactions={current.transactions}
                matches={matches}
              />
            ) : (
              <Loader text="Loading transactions..." />
            )}
          </Matches>

          <Field>
            <span>
              Words in the Description{count && formatMatches(count)}
            </span>
            <Input
              disabled={!current}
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
                disabled={!current}
                onChoose={choose}
              />
            ))}
          </CategoryChoices>
        </>
      )}

      {!loading && !current && !error && (
        <Alert
          text={
            hasSkipped
              ? "Only skipped transactions are left"
              : "No transactions without a category"
          }
          type="info"
        />
      )}
      {error && <Alert text={error} type="error" />}

      <StickyActions>
        {!current && hasSkipped ? (
          <Button variant="secondary" onClick={showSkipped}>
            Show Skipped
          </Button>
        ) : (
          <Button
            variant="secondary"
            disabled={!current}
            onClick={() => {
              if (!current) return;
              skip(current);
              showNext();
            }}
          >
            Skip
          </Button>
        )}
        <Button
          variant="quiet"
          disabled={!lastStep}
          onClick={() => {
            const undoneWord = undo();
            showNext();
            setEditedWord(undoneWord);
          }}
        >
          Undo
        </Button>
        <LastChoice role="status">
          {lastStep &&
            (lastStep.saved
              ? `${lastStep.saved.word} moved to ${lastStep.saved.subcategory}`
              : `${lastStep.group.word} skipped`)}
        </LastChoice>
        <Button
          variant="quiet"
          disabled={!current}
          aria-label="New Category"
          onClick={() => setAdding(true)}
        >
          {isPhone ? "New" : "New Category"}
        </Button>
        <Button variant="quiet" onClick={onClose}>
          Close
        </Button>
      </StickyActions>
    </Dialog>
  );
};

type CategoryChoiceProps = {
  name: string;
  categories: Category[];
  disabled: boolean;
  onChoose: (category: string, subcategory: string) => void;
};

const CategoryChoice = ({
  name,
  categories,
  disabled,
  onChoose,
}: CategoryChoiceProps) => (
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
            disabled={disabled}
            aria-label={`${name}, ${subcategory}`}
            onClick={() => onChoose(name, subcategory)}
          >
            <CategoryDot category={name} aria-hidden />
            {subcategory}
          </Button>
        ))}
    </Choices>
  </>
);

export default CategorizeTransactions;
