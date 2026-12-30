import { useState, type FormEvent, type ReactNode } from "react";

import Alert from "../Alert/Alert";
import Button from "../Button/Button";
import { Actions } from "../Layout/Layout";
import { FormGrid } from "./EditForm.styled";

type EditFormProps = {
  children: ReactNode;
  onSave: () => Promise<string | null>;
  onCancel: () => void;
  onDelete?: () => Promise<string | null>;
};

const EditForm = ({ children, onSave, onCancel, onDelete }: EditFormProps) => {
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState<"save" | "delete" | null>(null);

  const run = async (
    action: "save" | "delete",
    request: () => Promise<string | null>,
  ) => {
    if (pending) return;

    setError(null);
    setPending(action);
    setError(await request());
    setPending(null);
  };

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    void run("save", onSave);
  };

  return (
    <FormGrid onSubmit={handleSubmit}>
      {children}

      {error && <Alert text={error} type="error" />}

      <Actions className="full">
        <Button
          type="submit"
          loading={pending === "save"}
          disabled={pending === "delete"}
        >
          Save
        </Button>
        <Button type="button" variant="quiet" onClick={onCancel}>
          Cancel
        </Button>
        {onDelete && (
          <Button
            type="button"
            className="delete"
            variant="quiet"
            loading={pending === "delete"}
            disabled={pending === "save"}
            onClick={() => run("delete", onDelete)}
          >
            Delete
          </Button>
        )}
      </Actions>
    </FormGrid>
  );
};

export default EditForm;
