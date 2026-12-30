import { formatNumber } from "../../utils/utils";
import { Box, Dot, Name, Row, Rows, Value } from "./ChartTooltip.styled";

export type TooltipRow = {
  name: string;
  value?: string;
  color?: string;
};

type TooltipBoxProps = {
  title: string;
  rows: TooltipRow[];
  extraRows?: TooltipRow[];
};

type ChartTooltipProps<Point, Label> = {
  formatValue?: (value: number) => string;
  formatLabel?: (label: Label) => string;
  getColor?: (value: number) => string;
  getExtraRows?: (point: Point) => TooltipRow[];
  active?: boolean;
  label?: Label;
  payload?: { name: string; value: number; color: string; payload: Point }[];
};

const renderRow = ({ name, value, color }: TooltipRow, index: number) => (
  <Row key={index}>
    <Dot color={color} />
    <Name>{name}</Name>
    {value !== undefined && <Value>{value}</Value>}
  </Row>
);

export const TooltipBox = ({ title, rows, extraRows = [] }: TooltipBoxProps) => (
  <Box role="status" aria-live="assertive">
    <p>{title}</p>
    <Rows>{rows.map(renderRow)}</Rows>
    {extraRows.length > 0 && <Rows>{extraRows.map(renderRow)}</Rows>}
  </Box>
);

const ChartTooltip = <Point, Label>({
  formatValue = formatNumber,
  formatLabel = String,
  getColor,
  getExtraRows,
  active,
  label,
  payload,
}: ChartTooltipProps<Point, Label>) => {
  if (!active || !payload?.length || label === undefined) return null;

  return (
    <TooltipBox
      title={formatLabel(label)}
      rows={payload.map(({ name, value, color }) => ({
        name,
        value: formatValue(value),
        color: getColor ? getColor(value) : color,
      }))}
      extraRows={getExtraRows?.(payload[0].payload)}
    />
  );
};

export default ChartTooltip;
