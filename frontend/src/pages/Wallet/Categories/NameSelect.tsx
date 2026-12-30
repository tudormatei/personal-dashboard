import { useState } from "react";
import { FaTimes } from "react-icons/fa";

import Button from "../../../components/Button/Button";
import { Field } from "../../../components/EditForm/EditForm.styled";
import Input from "../../../components/Input/Input";
import Select from "../../../components/Select/Select";
import { NewName } from "./Categories.styled";

type NameSelectProps = {
  label: string;
  value: string;
  options: string[];
  disabled?: boolean;
  onChange: (value: string) => void;
};

const NEW_NAME = "";

const NameSelect = ({
  label,
  value,
  options,
  disabled = false,
  onChange,
}: NameSelectProps) => {
  const [adding, setAdding] = useState(false);

  const input = (
    <Input
      required
      autoFocus={adding}
      aria-label={label}
      pattern=".*\S.*"
      maxLength={40}
      placeholder={`New ${label.toLowerCase()}`}
      value={value}
      onChange={(e) => onChange(e.target.value)}
    />
  );

  if (!disabled && options.length === 0)
    return (
      <Field>
        {label}
        {input}
      </Field>
    );

  if (!disabled && adding)
    return (
      <Field as="div">
        {label}
        <NewName>
          {input}
          <Button
            type="button"
            variant="quiet"
            aria-label={`Choose an existing ${label.toLowerCase()}`}
            onClick={() => {
              setAdding(false);
              onChange("");
            }}
          >
            <FaTimes aria-hidden />
          </Button>
        </NewName>
      </Field>
    );

  return (
    <Field as="div">
      {label}
      <Select
        label={label}
        value={value || null}
        disabled={disabled}
        onChange={(name) => {
          setAdding(name === NEW_NAME);
          onChange(name ?? "");
        }}
        options={[
          ...options.map((name) => ({ label: name, value: name })),
          { label: `New ${label}...`, value: NEW_NAME },
        ]}
      />
    </Field>
  );
};

export default NameSelect;
