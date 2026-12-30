import { useState } from "react";

import Button from "../../components/Button/Button";
import Dialog from "../../components/Dialog/Dialog";
import { Section } from "../../components/Layout/Layout";
import ShowMore from "../../components/ShowMore/ShowMore";
import Table from "../../components/Table/Table";
import { SubHeader } from "../../components/Typography/Headings";
import { colors } from "../../constants/styling";
import { useIsPhone } from "../../hooks/useIsPhone";
import { formatDate, formatDateDayMonth, formatMoney } from "../../utils/utils";
import ExpenseForm, {
  type Category,
  type Expense,
  type ExpenseValues,
} from "./ExpenseForm";

type ExpensesProps = {
  expenses: Expense[];
  categories: Category[];
  currency: string;
  onSave: (id: number, values: ExpenseValues) => Promise<string | null>;
  onDelete: (id: number) => Promise<string | null>;
};

const PAGE_SIZE = 10;

const Expenses = ({
  expenses,
  categories,
  currency,
  onSave,
  onDelete,
}: ExpensesProps) => {
  const isPhone = useIsPhone();
  const [editingId, setEditingId] = useState<number | null>(null);
  const [visible, setVisible] = useState(PAGE_SIZE);

  const edited = expenses.find(({ id }) => id === editingId);

  const handleSave = async (id: number, values: ExpenseValues) => {
    const failure = await onSave(id, values);
    if (!failure) setEditingId(null);
    return failure;
  };

  return (
    <Section>
      <SubHeader>Expenses</SubHeader>

      {edited && (
        <Dialog title="Edit Expense" onClose={() => setEditingId(null)}>
          <ExpenseForm
            initial={{
              category_id: edited.categoryId,
              amount: edited.amount,
              expense_date: edited.date.slice(0, 10),
            }}
            categories={categories}
            currency={currency}
            onSave={(values) => handleSave(edited.id, values)}
            onCancel={() => setEditingId(null)}
            onDelete={() => onDelete(edited.id)}
          />
        </Dialog>
      )}

      <Table
        empty="No expenses yet"
        headers={[
          "Category",
          "Date",
          { label: `Amount (${currency})`, className: "number" },
          { label: "Edit", className: "action", hidden: true },
        ]}
      >
        {expenses.slice(0, visible).map((expense) => (
          <tr key={expense.id}>
            <td className="wrap">{expense.categoryName}</td>
            <td>
              {isPhone
                ? formatDateDayMonth(expense.date)
                : formatDate(expense.date)}
            </td>
            <td className="number" style={{ color: colors.charts.loss }}>
              {formatMoney(-expense.amount)}
            </td>
            <td className="action">
              <Button
                variant="quiet"
                size="small"
                aria-label={`Edit ${expense.categoryName} expense of ${formatMoney(expense.amount, currency)}`}
                onClick={() => setEditingId(expense.id)}
              >
                Edit
              </Button>
            </td>
          </tr>
        ))}
      </Table>

      <ShowMore
        remaining={expenses.length - visible}
        onClick={() => setVisible(visible + 2 * PAGE_SIZE)}
      />
    </Section>
  );
};

export default Expenses;
