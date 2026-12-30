import { useState } from "react";

import type { components } from "../../types/api-routes";
import Button from "../Button/Button";
import Dialog from "../Dialog/Dialog";
import EditForm from "../EditForm/EditForm";
import { Field } from "../EditForm/EditForm.styled";
import Input from "../Input/Input";

export type HealthGoals = components["schemas"]["HealthGoals"];

type GoalButtonProps = {
  metric: keyof HealthGoals;
  label: string;
  unit: string;
  goal?: number | null;
  onSaved: (goals: HealthGoals) => void;
};

const GoalButton = ({
  metric,
  label,
  unit,
  goal,
  onSaved,
}: GoalButtonProps) => {
  const [open, setOpen] = useState(false);
  const [value, setValue] = useState("");
  const action = goal == null ? "Set" : "Edit";

  const openForm = () => {
    setValue(goal == null ? "" : String(goal));
    setOpen(true);
  };

  const send = async (
    method: "PUT" | "DELETE",
    failure: string,
    payload?: { value: number },
  ): Promise<string | null> => {
    try {
      const response = await fetch(`/api/health/goals/${metric}`, {
        method,
        headers: { "Content-Type": "application/json" },
        body: payload && JSON.stringify(payload),
      });

      if (!response.ok) {
        const { detail } = (await response.json()) as { detail: unknown };
        return typeof detail === "string" ? detail : failure;
      }

      onSaved((await response.json()) as HealthGoals);
      setOpen(false);
      return null;
    } catch {
      return failure;
    }
  };

  return (
    <>
      <Button
        variant="secondary"
        aria-label={`${action} ${label} Goal`}
        onClick={openForm}
      >
        {action} Goal
      </Button>

      {open && (
        <Dialog
          title={`${action} ${label} Goal`}
          onClose={() => setOpen(false)}
        >
          <EditForm
            onSave={() =>
              send("PUT", "Failed to save goal", { value: Number(value) })
            }
            onCancel={() => setOpen(false)}
            onDelete={
              goal == null
                ? undefined
                : () => send("DELETE", "Failed to delete goal")
            }
          >
            <Field className="full">
              {metric === "weight" ? `Goal (${unit})` : `Goal per Day (${unit})`}
              <Input
                data-autofocus
                type="number"
                required
                min={1}
                step="any"
                value={value}
                onChange={(e) => setValue(e.target.value)}
              />
            </Field>
          </EditForm>
        </Dialog>
      )}
    </>
  );
};

export default GoalButton;
