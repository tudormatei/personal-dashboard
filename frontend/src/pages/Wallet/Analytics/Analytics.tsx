import { useEffect, useState } from "react";
import Alert from "../../../components/Alert/Alert";
import { SplitGrid } from "../../../components/Layout/Layout";
import Loader from "../../../components/Loader/Loader";
import type { operations } from "../../../types/api-routes";
import type { AlertData, DateRange } from "../../../types/types";
import CategoriesPieChart from "./CategoriesPieChart";
import RecurringTransactions from "./RecurringTransactions/RecurringTransactions";
import TopCategories from "./TopCategories/TopCategories";

type CategoriesPieResponse =
  operations["get_categories_pie_api_bank_categories_pie_get"]["responses"][200]["content"]["application/json"];

type TopCategoriesResponse =
  operations["get_top_categories_api_bank_top_categories_get"]["responses"][200]["content"]["application/json"];

type RecurringResponse =
  operations["get_recurring_transactions_api_bank_recurring_get"]["responses"][200]["content"]["application/json"];

type AnalyticsData = {
  pie: CategoriesPieResponse;
  top: TopCategoriesResponse;
  recurring: RecurringResponse;
};

const fetchAnalytics = async <T,>(path: string, range: DateRange) => {
  const params = new URLSearchParams({
    start_date: range.start,
    end_date: range.end,
  });
  const response = await fetch(`/api/bank/${path}?${params.toString()}`);
  if (!response.ok) throw new Error(`Failed to load ${path}`);
  return (await response.json()) as T;
};

const Analytics = ({ range }: { range: DateRange }) => {
  const [loading, setLoading] = useState(false);
  const [alert, setAlert] = useState<AlertData | null>(null);
  const [data, setData] = useState<AnalyticsData | null>(null);

  useEffect(() => {
    let active = true;

    const loadAnalytics = async () => {
      setLoading(true);
      setAlert(null);
      setData(null);

      try {
        const [pie, top, recurring] = await Promise.all([
          fetchAnalytics<CategoriesPieResponse>("categories-pie", range),
          fetchAnalytics<TopCategoriesResponse>("top-categories", range),
          fetchAnalytics<RecurringResponse>("recurring", range),
        ]);
        if (active) setData({ pie, top, recurring });
      } catch {
        if (active)
          setAlert({ text: "Failed to load analytics", type: "error" });
      } finally {
        if (active) setLoading(false);
      }
    };

    void loadAnalytics();
    return () => {
      active = false;
    };
  }, [range]);

  return (
    <>
      {loading && <Loader text="Loading analytics..." />}
      {alert && <Alert {...alert} />}

      {data?.top && <TopCategories topCategories={data.top} />}

      {data?.pie && (
        <SplitGrid columns="2fr 3fr">
          <CategoriesPieChart pieData={data.pie} />
          {data.recurring && <RecurringTransactions recurring={data.recurring} />}
        </SplitGrid>
      )}
    </>
  );
};

export default Analytics;
