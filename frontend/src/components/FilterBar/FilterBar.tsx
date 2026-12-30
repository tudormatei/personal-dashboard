import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { CustomRange, DateFields, FilterForm } from "./FilterBar.styled";
import Alert from "../Alert/Alert";
import Button from "../Button/Button";
import { FiArrowRight } from "react-icons/fi";

import DateInput from "../DateInput/DateInput";
import SegmentedControl from "../SegmentedControl/SegmentedControl";
import type { components } from "../../types/api-routes";
import { toInputDate } from "../../utils/utils";

type ImportCoverage = components["schemas"]["ImportCoverage"];

type Range = number | "all";

type FilterBarProps = {
  onFilter: (startDate: string, endDate: string) => void | Promise<void>;
  defaultRange?: Range;
  source?: "Weight" | "Macros" | "Workouts" | "Wallet";
  children?: ReactNode;
};

const getToday = () => new Date();

const QUICK_RANGES: { label: string; value: Range }[] = [
  { label: "1M", value: 1 },
  { label: "3M", value: 3 },
  { label: "6M", value: 6 },
  { label: "1Y", value: 12 },
  { label: "All", value: "all" },
];

const FIRST_DATE = "2020-01-01";

const getRangeStart = (end: Date, months: number) => {
  const year = end.getFullYear();
  const month = end.getMonth() - months;
  const lastDay = new Date(year, month + 1, 0).getDate();

  return toInputDate(
    new Date(year, month, Math.min(end.getDate(), lastDay) + 1),
  );
};

const fetchImportedRange = async (source: string) => {
  const isWallet = source === "Wallet";
  const response = await fetch(
    isWallet ? "/api/bank/coverage" : "/api/health/coverage",
  );
  if (!response.ok) throw new Error("Failed to load imported dates");

  const coverage = ((await response.json()) as ImportCoverage[]).filter(
    (entry) => isWallet || entry.source === source,
  );
  if (coverage.length === 0) return null;

  return {
    first: coverage.map((entry) => entry.first_date).sort()[0],
    last: coverage.map((entry) => entry.last_date).sort().reverse()[0],
  };
};

type ImportedRange = Awaited<ReturnType<typeof fetchImportedRange>>;

const FilterBar = ({
  onFilter,
  defaultRange = 1,
  source,
  children,
}: FilterBarProps) => {
  const today = getToday();

  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<Range | null>(defaultRange);
  const [imported, setImported] = useState<ImportedRange>(null);
  const [importedFailed, setImportedFailed] = useState(false);
  const [startDate, setStartDate] = useState<string>(
    defaultRange === "all"
      ? FIRST_DATE
      : getRangeStart(today, defaultRange),
  );
  const [endDate, setEndDate] = useState<string>(toInputDate(today));

  useEffect(() => {
    let active = true;
    const range = source ? fetchImportedRange(source) : Promise.resolve(null);
    range
      .catch(() => {
        if (active) setImportedFailed(true);
        return null;
      })
      .then((range) => {
        if (!active) return;
        setImported(range);
        applyRange(defaultRange, range);
      });

    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const invalidRange = !startDate || !endDate || startDate > endDate;

  const runFilter = async (start: string, end: string) => {
    setLoading(true);
    try {
      await onFilter(start, end);
    } finally {
      setLoading(false);
    }
  };

  const applyRange = (months: Range, range: ImportedRange) => {
    const end = range ? new Date(`${range.last}T00:00:00`) : getToday();

    const nextStart =
      months === "all"
        ? (range?.first ?? FIRST_DATE)
        : getRangeStart(end, months);
    const nextEnd = toInputDate(end);

    setSelected(months);
    setStartDate(nextStart);
    setEndDate(nextEnd);
    void runFilter(nextStart, nextEnd);
  };

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    if (!loading && !invalidRange) void runFilter(startDate, endDate);
  };

  return (
    <>
      <FilterForm onSubmit={handleSubmit}>
        {children}
        <SegmentedControl
          label="Period"
          options={QUICK_RANGES}
          value={selected}
          disabled={loading}
          onChange={(months) => applyRange(months, imported)}
        />

        <CustomRange>
          <DateFields>
            <DateInput
              aria-label="Start date"
              value={startDate}
              max={endDate}
              onChange={(date) => {
                setSelected(null);
                setStartDate(date);
              }}
            />
            <FiArrowRight aria-hidden />
            <DateInput
              aria-label="End date"
              value={endDate}
              min={startDate}
              max={toInputDate(getToday())}
              onChange={(date) => {
                setSelected(null);
                setEndDate(date);
              }}
            />
          </DateFields>

          {selected === null && (
            <Button type="submit" loading={loading} disabled={invalidRange}>
              Apply
            </Button>
          )}
        </CustomRange>
      </FilterForm>

      {importedFailed && (
        <Alert text="Failed to load imported dates" type="error" />
      )}
    </>
  );
};

export default FilterBar;
