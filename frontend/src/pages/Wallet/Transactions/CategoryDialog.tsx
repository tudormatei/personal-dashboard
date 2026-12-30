import { useState } from "react";

import Dialog from "../../../components/Dialog/Dialog";
import EditForm from "../../../components/EditForm/EditForm";
import { Field } from "../../../components/EditForm/EditForm.styled";
import Input from "../../../components/Input/Input";
import {
  findWordError,
  getCategoryNames,
  getSubcategoryNames,
  requestBank,
  type CategoriesData,
  type Category,
  type CategoryWord,
} from "../Categories/api";
import NameSelect from "../Categories/NameSelect";
import { formatMatches, useWordMatches } from "../Categories/useWordMatches";
import { FullDescription } from "./Transactions.styled";

type CategoryDialogProps = {
  title?: string;
  description: string;
  suggestedWord: string;
  category: string;
  subcategory: string;
  categories: Category[];
  onSaved: (data: CategoriesData, saved: CategoryWord) => void;
  onClose: () => void;
};

const CategoryDialog = ({
  title = "Change Category",
  description,
  suggestedWord,
  categories,
  onSaved,
  onClose,
  ...current
}: CategoryDialogProps) => {
  const [word, setWord] = useState(suggestedWord);
  const [category, setCategory] = useState(
    current.subcategory ? current.category : "",
  );
  const [subcategory, setSubcategory] = useState(current.subcategory);
  const matches = useWordMatches(word, categories);

  const handleSave = async () => {
    const text = word.trim();
    const payload = {
      word: text,
      category: category.trim(),
      subcategory: subcategory.trim(),
    };
    if (!payload.category || !payload.subcategory)
      return "Choose a category and a subcategory";

    const invalid = findWordError(text, description);
    if (invalid) return invalid;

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
    <Dialog title={title} onClose={onClose}>
      <EditForm onSave={handleSave} onCancel={onClose}>
        <Field as="div" className="full">
          Description
          <FullDescription>{description}</FullDescription>
        </Field>
        <Field className="full">
          Words in the Description
          {matches && formatMatches(matches)}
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
