import type { FC } from "react";
import { AlertContainer } from "./Alert.styled";
import type { AlertData } from "../../types/types";

const Alert: FC<AlertData> = ({ text, type }) => {
  return (
    <AlertContainer type={type} role={type === "error" ? "alert" : "status"}>
      {text}
    </AlertContainer>
  );
};

export default Alert;
