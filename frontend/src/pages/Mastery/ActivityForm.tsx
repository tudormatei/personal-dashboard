import { useState } from "react";

import EditForm from "../../components/EditForm/EditForm";
import { Field } from "../../components/EditForm/EditForm.styled";
import Input from "../../components/Input/Input";

export type ActivityValues = {
  name: string;
  max_hours: number;
  starting_hours: number;
};

type ActivityFormProps = {
  initial?: { name: string; max_hours: number };
  onSave: (values: ActivityValues) => Promise<string | null>;
  onCancel: () => void;
  onDelete?: () => Promise<string | null>;
};

const ActivityForm = ({
  initial,
  onSave,
  onCancel,
  onDelete,
}: ActivityFormProps) => {
  const [name, setName] = useState(initial?.name ?? "");
  const [goal, setGoal] = useState(String(initial?.max_hours ?? 1000));
  const [startingHours, setStartingHours] = useState("0");

  return (
    <EditForm
      onSave={() =>
        onSave({
          name: name.trim(),
          max_hours: Number(goal),
          starting_hours: Number(startingHours),
        })
      }
      onCancel={onCancel}
      onDelete={onDelete}
    >
      <Field className="full">
        Activity
        <Input
          data-autofocus
          required
          pattern=".*\S.*"
          maxLength={60}
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
      </Field>

      <Field>
        Goal (hours)
        <Input
          type="number"
          required
          min={1}
          max={100000}
          step="any"
          value={goal}
          onChange={(e) => setGoal(e.target.value)}
        />
      </Field>

      {!initial && (
        <Field>
          Hours So Far
          <Input
            type="number"
            required
            min={0}
            max={100000}
            step="any"
            value={startingHours}
            onChange={(e) => setStartingHours(e.target.value)}
          />
        </Field>
      )}
    </EditForm>
  );
};

export default ActivityForm;
