import { useEffect, useState } from "react";

import Dialog from "../../../components/Dialog/Dialog";
import EditForm from "../../../components/EditForm/EditForm";
import { Field } from "../../../components/EditForm/EditForm.styled";
import Input from "../../../components/Input/Input";
import {
  countMatches,
  findInvalidWord,
  getCategoryNames,
  getSubcategoryNames,
  requestBank,
  type CategoriesData,
  type Category,
  type CategoryWord,
} from "../Categories/api";
import NameSelect from "../Categories/NameSelect";
import { FullDescription } from "./Transactions.styled";

type CategoryDialogProps = {
  description: string;
  category: string;
  subcategory: string;
  categories: Category[];
  onSaved: (data: CategoriesData, saved: CategoryWord) => void;
  onClose: () => void;
};

const COUNT_DEBOUNCE_MS = 300;

const getPayee = (description: string) =>
  description.split(" | ")[0].trim().slice(0, 100);

const CategoryDialog = ({
  description,
  categories,
  onSaved,
  onClose,
  ...current
}: CategoryDialogProps) => {
  const [word, setWord] = useState(getPayee(description));
  const [category, setCategory] = useState(
    current.subcategory ? current.category : "",
  );
  const [subcategory, setSubcategory] = useState(current.subcategory);
  const [matches, setMatches] = useState<number | null>(null);

  useEffect(() => {
    let active = true;
    const text = word.trim();

    const timeout = setTimeout(async () => {
      const result = findInvalidWord([text]) ? null : await countMatches(text);
      if (active) setMatches(result?.data?.transactions ?? null);
    }, COUNT_DEBOUNCE_MS);

    return () => {
      active = false;
      clearTimeout(timeout);
    };
  }, [word]);

  const handleSave = async () => {
    const text = word.trim();
    const payload = {
      word: text,
      category: category.trim(),
      subcategory: subcategory.trim(),
    };
    if (!payload.category || !payload.subcategory)
      return "Choose a category and a subcategory";

    const invalid = findInvalidWord([text]);
    if (invalid) return invalid;
    if (
      !description.toLowerCase().includes(text.replaceAll('"', "").toLowerCase())
    )
      return `"${text}" is not in this transaction`;

    const result = await requestBank<CategoriesData>(
      "category-words",
      "Failed to save category",
      "PUT",
      payload,
    );
    if (result.error !== null) return result.error;

    onSaved(result.data, payload);
    return null;
  };

  return (
    <Dialog title="Change Category" onClose={onClose}>
      <EditForm onSave={handleSave} onCancel={onClose}>
        <Field as="div" className="full">
          Description
          <FullDescription>{description}</FullDescription>
        </Field>
        <Field className="full">
          Words in the Description
          {matches !== null &&
            ` (${matches} ${matches === 1 ? "transaction" : "transactions"})`}
          <Input
            data-autofocus
            required
            maxLength={100}
            value={word}
            onChange={(e) => setWord(e.target.value)}
          />
        </Field>
        <NameSelect
          label="Category"
          value={category}
          options={getCategoryNames(categories)}
          onChange={(name) => {
            setCategory(name);
            setSubcategory("");
          }}
        />
        <NameSelect
          key={category}
          label="Subcategory"
          disabled={!category}
          value={subcategory}
          options={getSubcategoryNames(categories, category)}
          onChange={setSubcategory}
        />
      </EditForm>
    </Dialog>
  );
};

export default CategoryDialog;
