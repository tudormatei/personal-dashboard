import { useEffect, type Dispatch, type SetStateAction } from "react";

import type { AlertData } from "../../types/types";
import { ToastMessage, ToastRegion } from "./Toast.styled";

type ToastProps = {
  toast: AlertData | null;
  setToast: Dispatch<SetStateAction<AlertData | null>>;
};

const Toast = ({ toast, setToast }: ToastProps) => {
  useEffect(() => {
    if (!toast) return;

    const timeout = window.setTimeout(
      () => setToast(null),
      toast.type === "error" ? 6000 : 3000,
    );
    return () => clearTimeout(timeout);
  }, [toast, setToast]);

  return (
    <ToastRegion role="status">
      {toast && <ToastMessage type={toast.type}>{toast.text}</ToastMessage>}
    </ToastRegion>
  );
};

export default Toast;
