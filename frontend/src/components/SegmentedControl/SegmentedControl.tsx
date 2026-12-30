import { SegmentButton, Segments } from "./SegmentedControl.styled";

type SegmentedControlProps<T extends string | number> = {
  label: string;
  options: readonly { label: string; value: T }[];
  value: T | null;
  onChange: (value: T) => void;
  disabled?: boolean;
};

const SegmentedControl = <T extends string | number>({
  label,
  options,
  value,
  onChange,
  disabled,
}: SegmentedControlProps<T>) => (
  <Segments role="group" aria-label={label}>
    {options.map((option) => (
      <SegmentButton
        key={option.value}
        type="button"
        aria-pressed={option.value === value}
        disabled={disabled}
        onClick={() => onChange(option.value)}
      >
        {option.label}
      </SegmentButton>
    ))}
  </Segments>
);

export default SegmentedControl;
