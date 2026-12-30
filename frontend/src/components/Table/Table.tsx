import { Children, type ReactNode } from "react";
import { StyledTable, TableScroll } from "./Table.styled";

type Column = {
  label: string;
  className?: string;
  hidden?: boolean;
  width?: number;
};

type TableProps = {
  headers: (string | Column)[];
  empty: string;
  children: ReactNode;
  footer?: ReactNode;
  scrollable?: boolean;
};

const Table = ({
  headers,
  empty,
  children,
  footer,
  scrollable = false,
}: TableProps) => {
  const columns = headers.map((header): Column =>
    typeof header === "string" ? { label: header } : header,
  );

  return (
    <TableScroll scrollable={scrollable}>
      <StyledTable>
        <thead>
          <tr>
            {columns.map(({ label, className, hidden, width }) => (
              <th
                key={label}
                className={className}
                style={{ width }}
                aria-label={hidden ? label : undefined}
              >
                {!hidden && label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {Children.count(children) > 0 ? (
            children
          ) : (
            <tr>
              <td className="empty" colSpan={columns.length}>
                {empty}
              </td>
            </tr>
          )}
        </tbody>
        {footer && <tfoot>{footer}</tfoot>}
      </StyledTable>
    </TableScroll>
  );
};

export default Table;
