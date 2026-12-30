import {
  useEffect,
  useId,
  useRef,
  useState,
  type FC,
  type KeyboardEvent,
} from "react";
import {
  Arrow,
  Dropdown,
  OptionItem,
  OptionsList,
  Selected,
} from "./Select.styled";

type Option = { label: string; value: string | null };

type CustomSelectProps = {
  label: string;
  options: Option[];
  value?: string | null;
  onChange: (value: string | null) => void;
  disabled?: boolean;
};

const CustomSelect: FC<CustomSelectProps> = ({
  label,
  options,
  value,
  onChange,
  disabled,
}) => {
  const [open, setOpen] = useState(false);
  const [highlightedIndex, setHighlightedIndex] = useState(0);
  const ref = useRef<HTMLDivElement>(null);
  const highlightedRef = useRef<HTMLDivElement>(null);
  const listId = useId();

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node))
        setOpen(false);
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  useEffect(() => {
    if (open) highlightedRef.current?.scrollIntoView({ block: "nearest" });
  }, [open, highlightedIndex]);

  const selectedIndex = options.findIndex((o) => o.value === value);
  const selectedLabel = options[selectedIndex]?.label ?? "Select...";

  const openList = () => {
    setHighlightedIndex(Math.max(0, selectedIndex));
    setOpen(true);
  };

  const handleSelect = (val: string | null) => {
    onChange(val);
    setOpen(false);
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
    if (disabled) return;

    if (e.key === "Escape" || e.key === "Tab") {
      if (open && e.key === "Escape") {
        e.preventDefault();
        e.stopPropagation();
      }
      setOpen(false);
      return;
    }

    if (!["ArrowDown", "ArrowUp", "Enter", " "].includes(e.key)) return;
    e.preventDefault();

    if (!open) {
      openList();
      return;
    }

    if (e.key === "ArrowDown") {
      setHighlightedIndex((i) => Math.min(options.length - 1, i + 1));
    } else if (e.key === "ArrowUp") {
      setHighlightedIndex((i) => Math.max(0, i - 1));
    } else {
      handleSelect(options[highlightedIndex].value);
    }
  };

  return (
    <Dropdown ref={ref} disabled={disabled}>
      <Selected
        role="combobox"
        tabIndex={disabled ? -1 : 0}
        aria-label={label}
        aria-disabled={disabled}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listId}
        aria-activedescendant={
          open ? `${listId}-${highlightedIndex}` : undefined
        }
        disabled={disabled}
        onClick={() => !disabled && (open ? setOpen(false) : openList())}
        onKeyDown={handleKeyDown}
      >
        <span>{selectedLabel}</span> <Arrow open={open} />
      </Selected>
      {open && (
        <OptionsList id={listId} role="listbox" aria-label={label}>
          {options.map((option, index) => (
            <OptionItem
              key={option.value}
              id={`${listId}-${index}`}
              ref={index === highlightedIndex ? highlightedRef : undefined}
              role="option"
              aria-selected={option.value === value}
              selected={option.value === value}
              highlighted={index === highlightedIndex}
              onClick={() => handleSelect(option.value)}
            >
              {option.label}
            </OptionItem>
          ))}
        </OptionsList>
      )}
    </Dropdown>
  );
};

export default CustomSelect;
