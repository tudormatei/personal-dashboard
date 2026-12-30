export type AlertType = "error" | "success" | "info" | "warning";

export type AlertData = {
  text: string;
  type: AlertType;
};

export type DateRange = {
  start: string;
  end: string;
};
