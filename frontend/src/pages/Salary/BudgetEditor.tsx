import { useEffect, useState, type FormEvent } from "react";
import { FaTimes } from "react-icons/fa";

import Alert from "../../components/Alert/Alert";
import Button from "../../components/Button/Button";
import Dialog from "../../components/Dialog/Dialog";
import { Field } from "../../components/EditForm/EditForm.styled";
import Input from "../../components/Input/Input";
import { Actions } from "../../components/Layout/Layout";
import Table from "../../components/Table/Table";
import { colors } from "../../constants/styling";
import { useIsPhone } from "../../hooks/useIsPhone";
import { formatMoney, formatNumber } from "../../utils/utils";
import type { operations } from "../../types/api-routes";
import { BudgetFields, BudgetForm } from "./Salary.styled";

type SalaryState =
  operations["get_budget_month_api_salary_month__month_id__get"]["responses"][200]["content"]["application/json"];

type UpdateMonthRequest =
  operations["update_budget_month_api_salary_month__month_id__put"]["requestBody"]["content"]["application/json"];

type CategoryRowState = {
  key: number;
  id?: number;
  name: string;
  percentage: number;
  spent: number;
  percentText: string;
  amountText: string;
};

type BudgetEditorProps = {
  month: SalaryState["month"];
  categories: SalaryState["categories"];
  onSaved: (state: SalaryState) => void;
  onCancel: () => void;
};

const DISCARD_QUESTION = "Discard your changes to the budget?";

const toText = (value: number) =>
  value ? String(Math.round(value * 100) / 100) : "";

const amountOf = (percentage: number, salary: number) =>
  toText((percentage * salary) / 100);

const isBlank = (row: CategoryRowState) =>
  row.id === undefined && !row.name.trim() && !row.percentText;

const withBlankRow = (rows: CategoryRowState[]): CategoryRowState[] => {
  const last = rows[rows.length - 1];
  if (last && isBlank(last)) return rows;

  return [
    ...rows,
    {
      key: (last?.key ?? 0) + 1,
      name: "",
      percentage: 0,
      spent: 0,
      percentText: "",
      amountText: "",
    },
  ];
};

const findProblem = (
  label: string,
  salary: number,
  currency: string,
  rows: CategoryRowState[],
  total: number,
): string | null => {
  if (!label.trim()) return "Enter a name for the month";
  if (!(salary > 0)) return "Enter a salary above 0";
  if (!/^[A-Za-z]{3}$/.test(currency)) return "Use a 3-letter currency code";
  if (rows.some((row) => !row.name.trim())) return "Give every category a name";

  const empty = rows.find((row) => !(row.percentage > 0));
  if (empty) return `Give ${empty.name.trim()} a share above 0`;

  const names = rows.map((row) => row.name.trim().toLowerCase());
  if (new Set(names).size !== names.length)
    return "Two categories have the same name";

  if (total > 100) return "The categories add up to more than your salary";

  return null;
};

const BudgetEditor = ({
  month,
  categories,
  onSaved,
  onCancel,
}: BudgetEditorProps) => {
  const isPhone = useIsPhone();

  const [label, setLabel] = useState(month.label);
  const [salaryText, setSalaryText] = useState(toText(month.salary));
  const [currency, setCurrency] = useState(month.currency);
  const [rows, setRows] = useState<CategoryRowState[]>(() =>
    withBlankRow(
      categories.map((category, index) => ({
        key: index,
        id: category.id,
        name: category.name,
        percentage: category.percentage,
        spent: category.spent,
        percentText: toText(category.percentage),
        amountText: amountOf(category.percentage, month.salary),
      })),
    ),
  );
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dirty, setDirty] = useState(false);

  useEffect(() => {
    if (!dirty) return;

    const handleUnload = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", handleUnload);
    return () => window.removeEventListener("beforeunload", handleUnload);
  }, [dirty]);

  const handleCancel = () => {
    if (!dirty || window.confirm(DISCARD_QUESTION)) onCancel();
  };

  const salary = Number(salaryText);
  const filled = rows.filter((row) => !isBlank(row));
  const total =
    Math.round(filled.reduce((sum, row) => sum + row.percentage, 0) * 100) /
    100;
  const unallocatedColor = total > 100 ? colors.charts.loss : undefined;

  const updateRow = (key: number, changes: Partial<CategoryRowState>) =>
    setRows((prev) =>
      withBlankRow(
        prev.map((row) => (row.key === key ? { ...row, ...changes } : row)),
      ),
    );

  const changeSalary = (text: string) => {
    setSalaryText(text);
    setRows((prev) =>
      prev.map((row) => ({
        ...row,
        amountText: amountOf(row.percentage, Number(text)),
      })),
    );
  };

  const changePercent = (key: number, text: string) =>
    updateRow(key, {
      percentage: Number(text),
      percentText: text,
      amountText: amountOf(Number(text), salary),
    });

  const changeAmount = (key: number, text: string) => {
    const percentage = (Number(text) / salary) * 100;
    updateRow(key, {
      percentage,
      percentText: toText(percentage),
      amountText: text,
    });
  };

  const removeRow = (row: CategoryRowState) => {
    if (
      row.spent > 0 &&
      !window.confirm(
        `Remove ${row.name}? Its ${formatMoney(row.spent, currency)} of expenses will be deleted when you save.`,
      )
    )
      return;

    setError(null);
    setDirty(true);
    setRows((prev) => prev.filter(({ key }) => key !== row.key));
  };

  const save = async (event: FormEvent) => {
    event.preventDefault();

    const problem = findProblem(label, salary, currency, filled, total);
    setError(problem);
    if (problem) return;

    const payload: UpdateMonthRequest = {
      label,
      salary,
      currency,
      categories: filled.map(({ id, name, percentage }) => ({
        id,
        name,
        percentage,
      })),
    };

    setSaving(true);
    try {
      const response = await fetch(`/api/salary/month/${month.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        const body = await response.json().catch(() => null);
        setError(
          typeof body?.detail === "string"
            ? body.detail
            : "Failed to save budget",
        );
        return;
      }

      onSaved((await response.json()) as SalaryState);
    } catch {
      setError("Failed to save budget");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Dialog title="Edit Budget" maxWidth={640} onClose={handleCancel}>
      <BudgetForm
        onSubmit={save}
        onChange={() => {
          setError(null);
          setDirty(true);
        }}
        noValidate
      >
        <BudgetFields>
          <Field>
            Month
            <Input
              value={label}
              maxLength={60}
              onChange={(e) => setLabel(e.target.value)}
            />
          </Field>
          <Field>
            Salary
            <Input
              type="number"
              min={0}
              step="any"
              value={salaryText}
              onChange={(e) => changeSalary(e.target.value)}
            />
          </Field>
          <Field>
            Currency
            <Input
              value={currency}
              maxLength={3}
              onChange={(e) => setCurrency(e.target.value.toUpperCase())}
            />
          </Field>
        </BudgetFields>

        <Table
          empty="No categories yet"
          headers={[
            "Category",
            { label: "%", className: "number", width: isPhone ? 60 : 110 },
            { label: `Budget (${currency})`, className: "number", width: isPhone ? 80 : 150 },
            { label: "Remove", className: "action", hidden: true },
          ]}
          footer={
            <tr>
              <td style={{ color: unallocatedColor }}>
                {total > 100 ? "Over by" : "Unallocated"}
              </td>
              <td className="number" style={{ color: unallocatedColor }}>
                {formatNumber(Math.abs(100 - total))}
              </td>
              <td className="number" style={{ color: unallocatedColor }}>
                {formatMoney(Math.abs((salary * (100 - total)) / 100))}
              </td>
              <td />
            </tr>
          }
        >
          {rows.map((row) => {
            const name = row.name.trim() || "new category";

            return (
              <tr key={row.key}>
                <td>
                  <Input
                    aria-label="Category name"
                    placeholder="New category"
                    maxLength={60}
                    value={row.name}
                    onChange={(e) =>
                      updateRow(row.key, { name: e.target.value })
                    }
                  />
                </td>
                <td>
                  <Input
                    type="number"
                    min={0}
                    step="any"
                    aria-label={`Percentage for ${name}`}
                    value={row.percentText}
                    onChange={(e) => changePercent(row.key, e.target.value)}
                  />
                </td>
                <td>
                  <Input
                    type="number"
                    min={0}
                    step="any"
                    aria-label={`Budget for ${name}`}
                    disabled={!(salary > 0)}
                    value={row.amountText}
                    onChange={(e) => changeAmount(row.key, e.target.value)}
                  />
                </td>
                <td className="action">
                  {!isBlank(row) && (
                    <Button
                      type="button"
                      variant="quiet"
                      size="small"
                      aria-label={`Remove ${name}`}
                      onClick={() => removeRow(row)}
                    >
                      {isPhone ? <FaTimes aria-hidden /> : "Remove"}
                    </Button>
                  )}
                </td>
              </tr>
            );
          })}
        </Table>

        {error && <Alert text={error} type="error" />}

        <Actions>
          <Button type="submit" loading={saving}>
            Save
          </Button>
          <Button type="button" variant="quiet" onClick={handleCancel}>
            Cancel
          </Button>
        </Actions>
      </BudgetForm>
    </Dialog>
  );
};

export default BudgetEditor;
