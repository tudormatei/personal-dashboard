import { useState } from "react";

import DateInput from "../../components/DateInput/DateInput";
import EditForm from "../../components/EditForm/EditForm";
import { Field } from "../../components/EditForm/EditForm.styled";
import Input from "../../components/Input/Input";
import Select from "../../components/Select/Select";
import type { components } from "../../types/api-routes";
import { toInputDate } from "../../utils/utils";

export type Category = components["schemas"]["BudgetCategoryResponse"];
export type Expense = components["schemas"]["ExpenseResponse"];
export type ExpenseValues = components["schemas"]["UpdateExpenseRequest"];

type ExpenseFormProps = {
  initial: ExpenseValues;
  categories: Category[];
  currency: string;
  onSave: (values: ExpenseValues) => Promise<string | null>;
  onCancel: () => void;
  onDelete: () => Promise<string | null>;
};

const ExpenseForm = ({
  initial,
  categories,
  currency,
  onSave,
  onCancel,
  onDelete,
}: ExpenseFormProps) => {
  const [categoryId, setCategoryId] = useState(initial.category_id);
  const [amount, setAmount] = useState(String(initial.amount));
  const [date, setDate] = useState(initial.expense_date);

  return (
    <EditForm
      onSave={() =>
        onSave({
          category_id: categoryId,
          amount: Number(amount),
          expense_date: date,
        })
      }
      onCancel={onCancel}
      onDelete={onDelete}
    >
      <Field as="div" className="full">
        Category
        <Select
          label="Category"
          value={`${categoryId}`}
          onChange={(value) => setCategoryId(Number(value))}
          options={categories.map(({ id, name }) => ({
            label: name,
            value: `${id}`,
          }))}
        />
      </Field>
      <Field>
        Amount ({currency})
        <Input
          type="number"
          data-autofocus
          required
          min={0.01}
          step="any"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
        />
      </Field>
      <Field>
        Date
        <DateInput
          required
          max={toInputDate(new Date())}
          value={date}
          onChange={setDate}
        />
      </Field>
    </EditForm>
  );
};

export default ExpenseForm;
