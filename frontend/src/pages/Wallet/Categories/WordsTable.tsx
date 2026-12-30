import { useRef, type KeyboardEvent } from "react";
import { FaTimes } from "react-icons/fa";

import Button from "../../../components/Button/Button";
import Input from "../../../components/Input/Input";
import Table from "../../../components/Table/Table";
import { useIsPhone } from "../../../hooks/useIsPhone";
import { WordsList } from "./Categories.styled";

type WordsTableProps = {
  label: string;
  words: string[];
  onChange: (words: string[]) => void;
  getOwner?: (word: string) => string | undefined;
  autoFocus?: boolean;
};

const WordsTable = ({
  label,
  words,
  onChange,
  getOwner,
  autoFocus = false,
}: WordsTableProps) => {
  const isPhone = useIsPhone();
  const ref = useRef<HTMLDivElement>(null);
  const rows = [...words, ""];

  const changeWord = (index: number, text: string) =>
    onChange(
      index === words.length
        ? [...words, text]
        : words.map((word, i) => (i === index ? text : word)),
    );

  const handleKeyDown = (event: KeyboardEvent, index: number) => {
    if (event.key !== "Enter" || index === words.length) return;
    event.preventDefault();
    ref.current?.querySelectorAll("input")[index + 1].focus();
  };

  return (
    <WordsList className="full" ref={ref}>
      <Table
        scrollable
        empty=""
        headers={[label, { label: "Remove", className: "action", hidden: true }]}
      >
        {rows.map((word, index) => {
          const owner = getOwner?.(word.trim());

          return (
            <tr key={index}>
              <td>
                <Input
                  data-autofocus={
                    (autoFocus && index === words.length) || undefined
                  }
                  aria-label={index === words.length ? "New word" : "Word"}
                  placeholder="New word"
                  maxLength={100}
                  value={word}
                  onChange={(e) => changeWord(index, e.target.value)}
                  onKeyDown={(e) => handleKeyDown(e, index)}
                />
                {owner && <small>Moves here from {owner}</small>}
              </td>
              <td className="action">
                {index < words.length && (
                  <Button
                    type="button"
                    variant="quiet"
                    size="small"
                    aria-label={`Remove ${word || "word"}`}
                    onClick={() => onChange(words.filter((_, i) => i !== index))}
                  >
                    {isPhone ? <FaTimes aria-hidden /> : "Remove"}
                  </Button>
                )}
              </td>
            </tr>
          );
        })}
      </Table>
    </WordsList>
  );
};

export default WordsTable;
