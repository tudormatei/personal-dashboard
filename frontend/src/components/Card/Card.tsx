import { type ReactNode } from "react";
import { formatNumber } from "../../utils/utils";
import { CardContainer, CardNote, CardTitle, CardValue } from "./Card.styled";

type CardProps = {
  title?: string;
  value?: string | number | ReactNode;
  note?: string;
  children?: ReactNode;
}

export const Card = ({ title, value, note, children }: CardProps) => {
  return (
    <CardContainer>
      {title && <CardTitle>{title}</CardTitle>}
      {value !== undefined && (
        <CardValue>
          {typeof value === "number" ? formatNumber(value) : value}
        </CardValue>
      )}
      {note && <CardNote>{note}</CardNote>}
      {children}
    </CardContainer>
  );
};

export default Card;
