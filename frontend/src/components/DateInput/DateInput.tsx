import type { InputHTMLAttributes } from "react";
import { FiCalendar } from "react-icons/fi";

import { formatDate } from "../../utils/utils";
import { DateField, NativeDateInput } from "./DateInput.styled";

type DateInputProps = {
  value: string;
  onChange: (date: string) => void;
} & Pick<
  InputHTMLAttributes<HTMLInputElement>,
  "aria-label" | "min" | "max" | "required"
>;

const DateInput = ({ value, onChange, ...inputProps }: DateInputProps) => (
  <DateField>
    <span aria-hidden>{value ? formatDate(value) : "Select date"}</span>
    <FiCalendar aria-hidden />
    <NativeDateInput
      {...inputProps}
      type="date"
      value={value}
      onChange={(e) => onChange(e.target.value)}
      onClick={(e) => e.currentTarget.showPicker()}
    />
  </DateField>
);

export default DateInput;
