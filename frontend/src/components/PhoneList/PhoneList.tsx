import type { ReactNode } from "react";
import { FiChevronDown } from "react-icons/fi";

import { ItemDetails, ItemText, ItemValue, List } from "./PhoneList.styled";

type PhoneListItem = {
  key: string | number;
  title: string;
  subtitle: string;
  value: ReactNode;
  note?: ReactNode;
  details: [string, ReactNode][];
};

type PhoneListProps = {
  items: PhoneListItem[];
  empty: string;
  scrollable?: boolean;
};

const PhoneList = ({ items, empty, scrollable = false }: PhoneListProps) => (
  <List scrollable={scrollable}>
    {items.length === 0 && <p>{empty}</p>}
    {items.map(({ key, title, subtitle, value, note, details }) => (
      <details key={key}>
        <summary>
          <ItemText>
            <span>{title}</span>
            <small>{subtitle}</small>
          </ItemText>
          <ItemValue>
            <span>{value}</span>
            {note && <small>{note}</small>}
          </ItemValue>
          <FiChevronDown aria-hidden />
        </summary>
        <ItemDetails>
          {details.map(([label, detail]) => [
            <dt key={`${label}-label`}>{label}</dt>,
            <dd key={label}>{detail}</dd>,
          ])}
        </ItemDetails>
      </details>
    ))}
  </List>
);

export default PhoneList;
