import { useState } from "react";
import FilterBar from "../../components/FilterBar/FilterBar";
import SegmentedControl from "../../components/SegmentedControl/SegmentedControl";
import { HiddenH1 } from "../../components/Typography/Headings";
import type { DateRange } from "../../types/types";
import BrokerReport from "./BrokerReport";
import Overview from "./Overview";

const VIEWS = [
  { label: "Overview", value: "overview" },
  { label: "IBKR", value: "ibkr" },
  { label: "XTB", value: "xtb" },
] as const;

type View = (typeof VIEWS)[number]["value"];

const Investments = () => {
  const [view, setView] = useState<View>("overview");
  const [range, setRange] = useState<DateRange | null>(null);

  return (
    <>
      <HiddenH1>Investments</HiddenH1>
      <FilterBar onFilter={(start, end) => setRange({ start, end })}>
        <SegmentedControl
          label="Broker"
          options={VIEWS}
          value={view}
          onChange={setView}
        />
      </FilterBar>

      {range &&
        (view === "overview" ? (
          <Overview range={range} />
        ) : (
          <BrokerReport key={view} broker={view} range={range} />
        ))}
    </>
  );
};

export default Investments;
