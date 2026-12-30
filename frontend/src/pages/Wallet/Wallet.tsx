import { useState } from "react";
import FilterBar from "../../components/FilterBar/FilterBar";
import Loader from "../../components/Loader/Loader";
import { HiddenH1 } from "../../components/Typography/Headings";
import type { DateRange } from "../../types/types";
import Analytics from "./Analytics/Analytics";
import Summary from "./Summary";
import Transactions from "./Transactions/Transactions";
import WalletView from "./WalletView";

const Wallet = () => {
  const [range, setRange] = useState<DateRange | null>(null);
  const [categoryChanges, setCategoryChanges] = useState(0);

  return (
    <>
      <HiddenH1>Wallet</HiddenH1>

      <FilterBar
        source="Wallet"
        defaultRange="all"
        onFilter={(start, end) => setRange({ start, end })}
      >
        <WalletView value="/wallet" />
      </FilterBar>

      {!range && <Loader text="Loading wallet data..." />}

      {range && (
        <>
          <Summary range={range} />
          <Transactions
            range={range}
            onCategoryChange={() => setCategoryChanges((count) => count + 1)}
          />
          <Analytics key={categoryChanges} range={range} />
        </>
      )}
    </>
  );
};

export default Wallet;
