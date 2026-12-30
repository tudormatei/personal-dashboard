import { useState } from "react";

import Dialog from "../../../components/Dialog/Dialog";
import EditForm from "../../../components/EditForm/EditForm";
import { cleanWords, findInvalidWord } from "./api";
import WordsTable from "./WordsTable";

type EditOwnTransfersProps = {
  initial: string[];
  onSave: (phrases: string[]) => Promise<string | null>;
  onClose: () => void;
};

const EditOwnTransfers = ({
  initial,
  onSave,
  onClose,
}: EditOwnTransfersProps) => {
  const [words, setWords] = useState(initial);
  const cleaned = cleanWords(words);

  const handleClose = () => {
    if (
      cleaned.join("\n") === initial.join("\n") ||
      window.confirm("Discard your changes to your own transfers?")
    )
      onClose();
  };

  return (
    <Dialog title="Edit Own Transfers" onClose={handleClose}>
      <EditForm
        onSave={async () => findInvalidWord(cleaned) ?? onSave(cleaned)}
        onCancel={handleClose}
      >
        <WordsTable
          label="Skip on Upload if the Description Has"
          words={words}
          onChange={setWords}
          autoFocus
        />
      </EditForm>
    </Dialog>
  );
};

export default EditOwnTransfers;
