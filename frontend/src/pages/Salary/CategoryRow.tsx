import { useState } from "react";

import AmountForm from "../../components/AmountForm/AmountForm";
import Button from "../../components/Button/Button";
import { colors } from "../../constants/styling";
import { useIsPhone } from "../../hooks/useIsPhone";
import { formatMoney, formatNumber } from "../../utils/utils";
import type { Category } from "./ExpenseForm";

type CategoryRowProps = {
  category: Category;
  currency: string;
  onAdd: (amount: number) => Promise<boolean>;
};

const CategoryRow = ({ category, currency, onAdd }: CategoryRowProps) => {
  const isPhone = useIsPhone();
  const [open, setOpen] = useState(false);

  const { name, percentage, allocated, spent } = category;
  const left = allocated - spent;

  const handleAdd = async (amount: number) => {
    const added = await onAdd(amount);
    if (added) setOpen(false);
    return added;
  };

  const form = (
    <AmountForm
      label={`Expense amount for ${name}`}
      submitLabel={`Add expense to ${name}`}
      placeholder={currency}
      min={0.01}
      step="any"
      autoFocus={isPhone}
      onSubmit={handleAdd}
      onClose={isPhone ? () => setOpen(false) : undefined}
    />
  );

  if (isPhone && open)
    return (
      <tr>
        <td className="wrap">{name}</td>
        <td colSpan={3}>{form}</td>
      </tr>
    );

  return (
    <tr>
      <td className="wrap">{name}</td>
      <td className="number wide">{formatNumber(percentage)}</td>
      <td className="number wide">{formatMoney(allocated)}</td>
      <td className="number">
        {formatMoney(spent)}
        {isPhone && <small>of {formatMoney(allocated)}</small>}
      </td>
      <td
        className="number"
        style={{ color: left < 0 ? colors.charts.loss : undefined }}
      >
        {formatMoney(left)}
      </td>
      <td className="action">
        {isPhone ? (
          <Button
            variant="secondary"
            size="small"
            aria-label={`Add an expense to ${name}`}
            onClick={() => setOpen(true)}
          >
            Add
          </Button>
        ) : (
          form
        )}
      </td>
    </tr>
  );
};

export default CategoryRow;
