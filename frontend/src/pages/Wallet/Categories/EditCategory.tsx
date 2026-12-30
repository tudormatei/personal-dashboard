import { useState } from "react";

import Dialog from "../../../components/Dialog/Dialog";
import EditForm from "../../../components/EditForm/EditForm";
import { Field } from "../../../components/EditForm/EditForm.styled";
import Input from "../../../components/Input/Input";
import {
  cleanWords,
  findInvalidWord,
  getCategoryNames,
  type Category,
  type CategoryValues,
} from "./api";
import NameSelect from "./NameSelect";
import WordsTable from "./WordsTable";

type EditCategoryProps = {
  initial?: Category;
  categories: Category[];
  onSave: (values: CategoryValues) => Promise<string | null>;
  onClose: () => void;
  onDelete?: () => Promise<string | null>;
};

const EditCategory = ({
  initial,
  categories,
  onSave,
  onClose,
  onDelete,
}: EditCategoryProps) => {
  const [category, setCategory] = useState(initial?.category ?? "");
  const [subcategory, setSubcategory] = useState(initial?.subcategory ?? "");
  const [words, setWords] = useState(initial?.words ?? []);

  const cleaned = cleanWords(words);
  const dirty =
    category !== (initial?.category ?? "") ||
    subcategory !== (initial?.subcategory ?? "") ||
    cleaned.join("\n") !== (initial?.words ?? []).join("\n");

  const handleClose = () => {
    if (!dirty || window.confirm("Discard your changes to the category?"))
      onClose();
  };

  const handleSave = async () => {
    if (!category.trim()) return "Choose a category";

    return (
      findInvalidWord(cleaned) ??
      onSave({ category, subcategory, words: cleaned })
    );
  };

  const getOwner = (word: string) => {
    const owner = categories.find(
      ({ id, words }) =>
        id !== initial?.id &&
        words.some((owned) => owned.toLowerCase() === word.toLowerCase()),
    );
    return owner && `${owner.category}, ${owner.subcategory}`;
  };

  return (
    <Dialog
      title={initial ? "Edit Category" : "Add Category"}
      onClose={handleClose}
    >
      <EditForm onSave={handleSave} onCancel={handleClose} onDelete={onDelete}>
        <NameSelect
          label="Category"
          value={category}
          options={getCategoryNames(categories)}
          disabled={initial?.automatic}
          onChange={setCategory}
        />

        <Field>
          Subcategory
          <Input
            required
            disabled={initial?.automatic}
            pattern=".*\S.*"
            maxLength={40}
            value={subcategory}
            onChange={(e) => setSubcategory(e.target.value)}
          />
        </Field>

        <WordsTable
          label="Words in the Description"
          words={words}
          onChange={setWords}
          getOwner={getOwner}
          autoFocus={initial !== undefined}
        />
      </EditForm>
    </Dialog>
  );
};

export default EditCategory;
