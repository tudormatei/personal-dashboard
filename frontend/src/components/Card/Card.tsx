import { type ReactNode } from "react";
import { formatNumber } from "../../utils/utils";
import { CardContainer, CardTitle, CardValue } from "./Card.styled";

type CardProps = {
  title?: string;
  value?: string | number | ReactNode;
  children?: ReactNode;
}

export const Card = ({ title, value, children }: CardProps) => {
  return (
    <CardContainer>
      {title && <CardTitle>{title}</CardTitle>}
      {value !== undefined && (
        <CardValue>
          {typeof value === "number" ? formatNumber(value) : value}
        </CardValue>
      )}
      {children}
    </CardContainer>
  );
};

export default Card;
