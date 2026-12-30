import { useState } from "react";

import DateInput from "../../components/DateInput/DateInput";
import EditForm from "../../components/EditForm/EditForm";
import { Field } from "../../components/EditForm/EditForm.styled";
import Input from "../../components/Input/Input";
import type { components } from "../../types/api-routes";
import { toInputDate } from "../../utils/utils";

export type HoursValues = components["schemas"]["LoggedDayUpdateRequest"];

type HoursFormProps = {
  initial: HoursValues;
  onSave: (values: HoursValues) => Promise<string | null>;
  onCancel: () => void;
  onDelete: () => Promise<string | null>;
};

const HoursForm = ({ initial, onSave, onCancel, onDelete }: HoursFormProps) => {
  const [hours, setHours] = useState(String(initial.hours));
  const [date, setDate] = useState(initial.entry_date);

  return (
    <EditForm
      onSave={() => onSave({ hours: Number(hours), entry_date: date })}
      onCancel={onCancel}
      onDelete={onDelete}
    >
      <Field>
        Hours
        <Input
          type="number"
          data-autofocus
          required
          min={0.01}
          max={24}
          step="any"
          value={hours}
          onChange={(e) => setHours(e.target.value)}
        />
      </Field>
      <Field>
        Date
        <DateInput
          required
          max={toInputDate(new Date())}
          value={date}
          onChange={setDate}
        />
      </Field>
    </EditForm>
  );
};

export default HoursForm;
