import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { HiddenH1, SubHeader } from "../../components/Typography/Headings";
import {
  Actions,
  DashboardGrid,
  Section,
  SectionHeader,
  SplitGrid,
} from "../../components/Layout/Layout";

import Button from "../../components/Button/Button";
import Card from "../../components/Card/Card";
import ChartTooltip from "../../components/ChartTooltip/ChartTooltip";
import DonutChart from "../../components/DonutChart/DonutChart";
import Loader from "../../components/Loader/Loader";
import Alert from "../../components/Alert/Alert";
import Table from "../../components/Table/Table";
import Toast from "../../components/Toast/Toast";

import { useChartStyles } from "../../hooks/useChartStyles";
import { useIsPhone } from "../../hooks/useIsPhone";

import {
  ResponsiveContainer,
  Tooltip,
  Legend,
  BarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
} from "recharts";

import BudgetEditor from "./BudgetEditor";
import CategoryRow from "./CategoryRow";
import type { Category, ExpenseValues } from "./ExpenseForm";
import Expenses from "./Expenses";

import { chartStyles, colors } from "../../constants/styling";
import { formatAxisNumber, formatMoney } from "../../utils/utils";

import type { AlertData } from "../../types/types";
import type { operations } from "../../types/api-routes";

type SalaryStateResponse =
  operations["get_current_budget_month_api_salary_month_current_get"]["responses"][200]["content"]["application/json"];

type CreateExpenseRequest =
  operations["create_budget_expense_api_salary_categories__category_id__expenses_post"]["requestBody"]["content"]["application/json"];

const SalaryMonth = () => {
  const { monthId = "current" } = useParams<{ monthId: string }>();
  const navigate = useNavigate();
  const isPhone = useIsPhone();
  const chart = useChartStyles();

  const [loading, setLoading] = useState(true);
  const [alert, setAlert] = useState<AlertData | null>(null);
  const [editing, setEditing] = useState(false);
  const [state, setState] = useState<SalaryStateResponse | null>(null);
  const [toast, setToast] = useState<AlertData | null>(null);
  const [deletingMonth, setDeletingMonth] = useState(false);

  const loadState = useCallback(async () => {
    setAlert(null);
    try {
      const response = await fetch(`/api/salary/month/${monthId}`);

      if (response.status === 404) {
        navigate("/salary/months", { replace: true });
        return null;
      }

      if (!response.ok) throw new Error();

      const data = (await response.json()) as SalaryStateResponse;
      setState(data);
      return data;
    } catch {
      setAlert({ text: "Failed to load salary data", type: "error" });
      return null;
    } finally {
      setLoading(false);
    }
  }, [monthId, navigate]);

  useEffect(() => {
    loadState();
  }, [loadState]);

  const deleteMonth = async () => {
    const confirmed = window.confirm(
      `Delete ${state?.month.label}? This will also remove its categories and expenses.`,
    );

    if (!confirmed) return;

    setDeletingMonth(true);
    try {
      const response = await fetch(`/api/salary/month/${state?.month.id}`, { method: "DELETE" });
      if (!response.ok) throw new Error();
      navigate("/salary/months");
    } catch {
      setToast({ text: "Failed to delete month", type: "error" });
      setDeletingMonth(false);
    }
  };

  const sendExpense = async (
    method: string,
    path: string,
    failure: string,
    payload?: ExpenseValues | CreateExpenseRequest,
  ): Promise<string | null> => {
    try {
      const response = await fetch(`/api/salary/${path}`, {
        method,
        headers: { "Content-Type": "application/json" },
        body: payload && JSON.stringify(payload),
      });
      if (response.ok) return null;

      const { detail } = (await response.json()) as { detail: unknown };
      return typeof detail === "string" ? detail : failure;
    } catch {
      return failure;
    }
  };

  const deleteExpense = async (id: number) => {
    if (!window.confirm("Delete this expense?")) return null;

    const failure = await sendExpense("DELETE", `expenses/${id}`, "Failed to delete expense");
    if (failure) return failure;

    await loadState();
    setToast({ text: "Expense deleted", type: "success" });
    return null;
  };

  const editExpense = async (id: number, values: ExpenseValues) => {
    const failure = await sendExpense(
      "PUT",
      `expenses/${id}`,
      "Failed to save expense",
      values,
    );
    if (failure) return failure;

    await loadState();
    setToast({ text: "Expense saved", type: "success" });
    return null;
  };

  const addExpense = async (
    { id, name }: Category,
    amount: number,
  ) => {
    const lastDate = state?.expenses[0]?.date.slice(0, 10);
    const failure = await sendExpense(
      "POST",
      `categories/${id}/expenses`,
      `Failed to add expense to ${name}`,
      { amount, expense_date: state?.month.is_current ? undefined : lastDate },
    );
    if (failure) {
      setToast({ text: failure, type: "error" });
      return false;
    }

    const updated = await loadState();
    const category = updated?.categories.find((c) => c.id === id);
    const over = category ? category.spent - category.allocated : 0;
    const unit = state?.month.currency;
    setToast({
      text:
        `Added ${formatMoney(amount, unit)} to ${name}` +
        (over >= 0.01 ? `, ${formatMoney(over, unit)} over budget` : ""),
      type: "success",
    });
    return true;
  };

  if (!state)
    return (
      <>
        <HiddenH1>Salary</HiddenH1>
        {loading && <Loader text="Loading salary data..." />}
        {alert && <Alert {...alert} />}
      </>
    );

  const { month, categories, expenses } = state;
  const { salary, currency, is_current: isCurrent } = month;
  const totalSpent = categories.reduce((acc, c) => acc + c.spent, 0);
  const allocatedPercentage = categories.reduce((acc, c) => acc + c.percentage, 0);
  const unallocated = (salary * (100 - allocatedPercentage)) / 100;
  const remaining = salary - totalSpent;
  const unallocatedPercentage = Math.round((100 - allocatedPercentage) * 100) / 100;
  const allocation = [
    ...categories.map((c) => ({
      name: c.name,
      amount: c.allocated,
      share: c.percentage,
      color: undefined,
    })),
    ...(unallocatedPercentage > 0
      ? [
          {
            name: "Unallocated",
            amount: unallocated,
            share: unallocatedPercentage,
            color: colors.textMuted,
          },
        ]
      : []),
  ];

  return (
    <>
      <HiddenH1>Salary</HiddenH1>
      <Toast toast={toast} setToast={setToast} />

      {editing && (
        <BudgetEditor
          month={month}
          categories={categories}
          onSaved={(data) => {
            setState(data);
            setEditing(false);
            setToast({ text: "Budget saved", type: "success" });
          }}
          onCancel={() => setEditing(false)}
        />
      )}

      <Section>
        <SectionHeader>
          <SubHeader>Summary ({month.label})</SubHeader>

          <Actions>
            <Button
              variant="quiet"
              aria-label={`Delete ${month.label}`}
              loading={deletingMonth}
              onClick={deleteMonth}
            >
              Delete
            </Button>

            <Button variant="quiet" onClick={() => navigate("/salary/months")}>
              All Months
            </Button>

            {isCurrent && (
              <Button variant="secondary" onClick={() => setEditing(true)}>
                Edit Budget
              </Button>
            )}
          </Actions>
        </SectionHeader>

        <DashboardGrid>
          <Card title="Salary" value={formatMoney(salary, currency)} />
          <Card title="Spent" value={formatMoney(totalSpent, currency)} />
          <Card
            title="Remaining"
            value={
              <span style={{ color: remaining < 0 ? colors.charts.loss : "inherit" }}>
                {formatMoney(remaining, currency)}
              </span>
            }
          />
          <Card
            title="Unallocated"
            value={formatMoney(unallocated, currency)}
          />
        </DashboardGrid>
      </Section>

      {alert && <Alert {...alert} />}

      <SplitGrid>
        <Section>
          <SubHeader>Budget</SubHeader>

          <Table
            empty="No categories yet"
            headers={[
              "Category",
              { label: "%", className: "number wide" },
              { label: `Budget (${currency})`, className: "number wide" },
              { label: `Spent (${currency})`, className: "number" },
              { label: `Left (${currency})`, className: "number" },
              { label: "Add Expense", className: "action", hidden: isPhone },
            ]}
          >
            {categories.map((category) => (
              <CategoryRow
                key={category.id}
                category={category}
                currency={currency}
                onAdd={(amount) => addExpense(category, amount)}
              />
            ))}
          </Table>
        </Section>

        {categories.length > 0 && (
          <Section>
            <SubHeader>Allocation</SubHeader>

            <DonutChart data={allocation} currency={currency} />
          </Section>
        )}

        <Expenses
          expenses={expenses}
          categories={categories}
          currency={currency}
          onSave={editExpense}
          onDelete={deleteExpense}
        />

        {categories.length > 0 && (
          <Section>
            <SubHeader>Spending</SubHeader>

            <ResponsiveContainer width="100%" height={chartStyles.height}>
              <BarChart
                data={categories.map((c) => ({
                  name: c.name,
                  Spent: c.spent,
                  Remaining: Math.max(0, c.allocated - c.spent),
                  budget: c.allocated,
                }))}
                layout="vertical"
                margin={chart.margin}
              >
                <CartesianGrid {...chartStyles.grid} />
                <XAxis
                  {...chart.xAxis}
                  type="number"
                  tickFormatter={(value) => formatAxisNumber(value, isPhone)}
                />
                <YAxis {...chart.categoryAxis} dataKey="name" />
                <Tooltip
                  {...chart.tooltip}
                  content={
                    <ChartTooltip
                      formatValue={(value) => formatMoney(value, currency)}
                      getExtraRows={({ budget }: { budget: number }) => [
                        { name: "Budget", value: formatMoney(budget, currency) },
                      ]}
                    />
                  }
                />
                <Legend {...chartStyles.legend} />
                <Bar dataKey="Spent" fill={colors.charts.loss} stackId="budget" />
                <Bar dataKey="Remaining" fill={colors.charts.profit} stackId="budget" />
              </BarChart>
            </ResponsiveContainer>
          </Section>
        )}
      </SplitGrid>

    </>
  );
};

export default SalaryMonth;
