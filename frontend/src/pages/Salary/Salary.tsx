import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { HiddenH1, SubHeader } from "../../components/Typography/Headings";
import { Section, SectionHeader } from "../../components/Layout/Layout";
import Loader from "../../components/Loader/Loader";
import Alert from "../../components/Alert/Alert";
import Button from "../../components/Button/Button";

import {
  CurrentBadge,
  MonthCard,
  MonthCardLabel,
  MonthCardSalary,
  MonthCardStats,
  MonthsGrid,
} from "./Salary.styled";

import { colors } from "../../constants/styling";
import { formatMoney } from "../../utils/utils";

import type { AlertData } from "../../types/types";
import type { operations } from "../../types/api-routes";

type BudgetMonthListItem =
  operations["get_budget_month_history_api_salary_months_get"]["responses"][200]["content"]["application/json"][number];

type CreateMonthRequest =
  operations["create_budget_month_api_salary_month_post"]["requestBody"]["content"]["application/json"];

const nextMonthLabel = (months: BudgetMonthListItem[]) => {
  const taken = new Set(months.map((month) => month.label.toLowerCase()));
  const date = new Date();
  date.setDate(1);

  for (;;) {
    const label = date.toLocaleString("en-GB", {
      month: "long",
      year: "numeric",
    });
    if (!taken.has(label.toLowerCase())) return label;
    date.setMonth(date.getMonth() + 1);
  }
};

const Salary = () => {
  const navigate = useNavigate();

  const [loading, setLoading] = useState(true);
  const [alert, setAlert] = useState<AlertData | null>(null);
  const [creating, setCreating] = useState(false);
  const [months, setMonths] = useState<BudgetMonthListItem[]>([]);

  const loadMonths = useCallback(async () => {
    setLoading(true);
    setAlert(null);
    try {
      const response = await fetch("/api/salary/months");
      if (!response.ok) throw new Error();
      setMonths((await response.json()) as BudgetMonthListItem[]);
    } catch {
      setAlert({ text: "Failed to load months", type: "error" });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadMonths();
  }, [loadMonths]);

  const handleNewMonth = async () => {
    const label = nextMonthLabel(months);
    const currentMonth = months.find((m) => m.is_current);

    if (
      currentMonth &&
      !window.confirm(
        `Start ${label} with the same salary and categories? ${currentMonth.label} will be closed.`,
      )
    )
      return;

    setCreating(true);
    try {
      const payload: CreateMonthRequest = { label };
      const response = await fetch("/api/salary/month", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!response.ok) throw new Error();
      const data = await response.json();
      navigate(`/salary/${data.month.id}`);
    } catch {
      setAlert({ text: "Failed to create month", type: "error" });
      setCreating(false);
    }
  };

  return (
    <>
      <HiddenH1>Salary</HiddenH1>

      <Section>
        <SectionHeader>
          <SubHeader>All Months</SubHeader>
          {!loading && (
            <Button variant="secondary" loading={creating} onClick={handleNewMonth}>
              New Month
            </Button>
          )}
        </SectionHeader>

        {loading && <Loader text="Loading months..." />}

        {alert && <Alert {...alert} />}

        {!loading && !alert && months.length === 0 && (
          <Alert text="No months yet" type="info" />
        )}

        {!loading && (
          <MonthsGrid>
            {months.map((month) => {
              const left = month.salary - month.total_spent;
              return (
                <MonthCard
                  key={month.id}
                  to={`/salary/${month.id}`}
                >
                  <MonthCardLabel>
                    {month.label}
                    {month.is_current && <CurrentBadge>Live</CurrentBadge>}
                  </MonthCardLabel>

                  <MonthCardSalary>
                    {formatMoney(month.salary, month.currency)}
                  </MonthCardSalary>

                  <MonthCardStats>
                    <span>
                      Spent {formatMoney(month.total_spent, month.currency)}
                    </span>
                    <span
                      style={{
                        color: left < 0 ? colors.charts.loss : colors.textMuted,
                      }}
                    >
                      {formatMoney(left, month.currency)} left
                    </span>
                  </MonthCardStats>
                </MonthCard>
              );
            })}
          </MonthsGrid>
        )}
      </Section>
    </>
  );
};

export default Salary;
