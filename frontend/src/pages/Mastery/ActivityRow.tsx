import { useState } from "react";

import AmountForm from "../../components/AmountForm/AmountForm";
import Button from "../../components/Button/Button";
import { useIsPhone } from "../../hooks/useIsPhone";
import type { operations } from "../../types/api-routes";
import { formatNumber } from "../../utils/utils";

export type Activity =
  operations["get_mastery_activity_api_mastery__activity_id__get"]["responses"][200]["content"]["application/json"];

type ActivityRowProps = {
  activity: Activity;
  onLog: (hours: number) => Promise<boolean>;
  onEdit: () => void;
};

const ActivityRow = ({ activity, onLog, onEdit }: ActivityRowProps) => {
  const isPhone = useIsPhone();
  const [open, setOpen] = useState(false);

  const { name, stats, next_milestone: next } = activity;

  const handleLog = async (hours: number) => {
    const logged = await onLog(hours);
    if (logged) setOpen(false);
    return logged;
  };

  const form = (
    <AmountForm
      label={`Hours to log for ${name}`}
      submitLabel={`Log hours for ${name}`}
      initialValue="1"
      min={0.01}
      max={24}
      step="any"
      autoFocus={isPhone}
      onSubmit={handleLog}
      onClose={isPhone ? () => setOpen(false) : undefined}
    />
  );

  if (isPhone && open)
    return (
      <tr>
        <td className="wrap">{name}</td>
        <td colSpan={4}>{form}</td>
      </tr>
    );

  return (
    <tr>
      <td className="wrap">{name}</td>
      <td className="wide wider">{activity.current_level}</td>
      <td className="wide wider wrap">
        {next ? `${next.label} in ${formatNumber(next.distance_hours)} h` : "-"}
      </td>
      <td className="number">{formatNumber(activity.total_hours)}</td>
      <td className="number wide wider">{formatNumber(activity.max_hours)}</td>
      <td className="number">{formatNumber(stats.progress_pct)}</td>
      <td className="number wide wider">{stats.streak_days}</td>
      <td className="action">
        {isPhone ? (
          <Button
            variant="secondary"
            size="small"
            aria-label={`Log hours for ${name}`}
            onClick={() => setOpen(true)}
          >
            Log
          </Button>
        ) : (
          form
        )}
      </td>
      <td className="action">
        <Button
          variant="quiet"
          size="small"
          aria-label={`Edit ${name}`}
          onClick={onEdit}
        >
          Edit
        </Button>
      </td>
    </tr>
  );
};

export default ActivityRow;
