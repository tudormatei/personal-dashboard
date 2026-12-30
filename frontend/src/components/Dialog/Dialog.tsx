import {
  useId,
  useLayoutEffect,
  useRef,
  type KeyboardEvent,
  type PointerEvent,
  type ReactNode,
  type SyntheticEvent,
} from "react";

import { SubHeader } from "../Typography/Headings";
import { DialogContent, StyledDialog } from "./Dialog.styled";

type DialogProps = {
  title: string;
  maxWidth?: number;
  onClose: () => void;
  children: ReactNode;
};

const Dialog = ({ title, maxWidth = 440, onClose, children }: DialogProps) => {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  useLayoutEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;

    dialog.showModal();
    (dialog.querySelector<HTMLElement>("[data-autofocus]") ?? dialog).focus();
    return () => dialog.close();
  }, []);

  const handleCancel = (event: SyntheticEvent) => {
    if (event.target !== event.currentTarget) return;
    event.preventDefault();
    onClose();
  };

  const handleKeyDown = (event: KeyboardEvent) => {
    if (event.key !== "Escape") return;
    event.preventDefault();
    onClose();
  };

  const handlePointerDown = (event: PointerEvent) => {
    if (event.target === event.currentTarget) onClose();
  };

  return (
    <StyledDialog
      ref={ref}
      tabIndex={-1}
      maxWidth={maxWidth}
      aria-labelledby={titleId}
      onCancel={handleCancel}
      onKeyDown={handleKeyDown}
      onPointerDown={handlePointerDown}
    >
      <DialogContent>
        <SubHeader id={titleId}>{title}</SubHeader>
        {children}
      </DialogContent>
    </StyledDialog>
  );
};

export default Dialog;
