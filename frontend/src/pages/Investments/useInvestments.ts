import { useEffect, useState } from "react";
import type { AlertData, DateRange } from "../../types/types";

export const useInvestments = <T>(path: string, range: DateRange) => {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [alert, setAlert] = useState<AlertData | null>(null);

  useEffect(() => {
    let active = true;

    const fetchInvestments = async () => {
      setLoading(true);
      setAlert(null);
      setData(null);

      const url = new URL(`/api/investments/${path}`, window.location.origin);
      url.searchParams.set("start_date", range.start);
      url.searchParams.set("end_date", range.end);

      try {
        const response = await fetch(url);
        const hasDetail = response.status === 404 || response.status === 502;
        if (!response.ok && !hasDetail) throw new Error();

        const json = await response.json();
        if (!active) return;

        if (hasDetail) {
          setAlert({
            text: (json as { detail: string }).detail,
            type: response.status === 404 ? "info" : "error",
          });
          return;
        }

        if (json === null)
          setAlert({
            text: "No investment data found for this period",
            type: "info",
          });
        setData(json as T | null);
      } catch {
        if (active)
          setAlert({ text: "Failed to load investment data", type: "error" });
      } finally {
        if (active) setLoading(false);
      }
    };

    void fetchInvestments();
    return () => {
      active = false;
    };
  }, [path, range]);

  return { data, loading, alert };
};
