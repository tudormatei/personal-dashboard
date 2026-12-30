import { useNavigate } from "react-router-dom";

import SegmentedControl from "../../components/SegmentedControl/SegmentedControl";

const VIEWS = [
  { label: "Overview", value: "/wallet" },
  { label: "Categories", value: "/wallet/categories" },
] as const;

type WalletViewProps = {
  value: (typeof VIEWS)[number]["value"];
};

const WalletView = ({ value }: WalletViewProps) => {
  const navigate = useNavigate();

  return (
    <SegmentedControl
      label="View"
      options={VIEWS}
      value={value}
      onChange={(path) => navigate(path)}
    />
  );
};

export default WalletView;
