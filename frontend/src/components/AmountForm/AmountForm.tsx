import {
  useState,
  type FormEvent,
  type InputHTMLAttributes,
  type KeyboardEvent,
} from "react";
import { FaTimes } from "react-icons/fa";

import { useIsPhone } from "../../hooks/useIsPhone";
import Button from "../Button/Button";
import Input from "../Input/Input";
import { AmountFields } from "./AmountForm.styled";

type AmountFormProps = {
  label: string;
  submitLabel: string;
  initialValue?: string;
  onSubmit: (amount: number) => Promise<boolean>;
  onClose?: () => void;
} & Pick<
  InputHTMLAttributes<HTMLInputElement>,
  "placeholder" | "min" | "max" | "step" | "autoFocus"
>;

const AmountForm = ({
  label,
  submitLabel,
  initialValue = "",
  onSubmit,
  onClose,
  ...inputProps
}: AmountFormProps) => {
  const isPhone = useIsPhone();
  const [value, setValue] = useState(initialValue);
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (saving) return;

    setSaving(true);
    const saved = await onSubmit(Number(value));
    setSaving(false);
    if (saved) setValue(initialValue);
  };

  const handleKeyDown = (event: KeyboardEvent) => {
    if (event.key === "Escape") onClose?.();
  };

  return (
    <AmountFields onSubmit={handleSubmit} onKeyDown={handleKeyDown}>
      <Input
        type="number"
        aria-label={label}
        required
        value={value}
        onChange={(e) => setValue(e.target.value)}
        {...inputProps}
      />
      <Button
        type="submit"
        size="small"
        variant={isPhone ? "primary" : "secondary"}
        loading={saving}
        aria-label={submitLabel}
      >
        Add
      </Button>
      {onClose && (
        <Button
          type="button"
          size="small"
          variant="quiet"
          aria-label="Cancel"
          onClick={onClose}
        >
          <FaTimes aria-hidden />
        </Button>
      )}
    </AmountFields>
  );
};

export default AmountForm;
