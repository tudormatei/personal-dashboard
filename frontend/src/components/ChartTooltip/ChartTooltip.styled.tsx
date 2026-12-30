import styled from "@emotion/styled";
import { chartStyles, colors, radii, spacing } from "../../constants/styling";

export const Box = styled.div`
  display: grid;
  gap: ${spacing.xs};
  max-width: 320px;
  padding: ${chartStyles.tooltip.padding};
  border: ${chartStyles.tooltip.border};
  border-radius: ${chartStyles.tooltip.borderRadius};
  background-color: ${chartStyles.tooltip.backgroundColor};
  color: ${chartStyles.tooltip.color};
  font-size: ${chartStyles.tooltip.fontSize};
`;

export const Rows = styled.ul`
  display: grid;
  gap: ${spacing.xs};
  margin: 0;
  padding: 0;
  list-style: none;

  & + & {
    padding-top: ${spacing.xs};
    border-top: 1px solid ${colors.border};
  }
`;

export const Row = styled.li`
  display: flex;
  align-items: baseline;
  gap: ${spacing.sm};
`;

export const Dot = styled.span<{ color?: string }>`
  flex-shrink: 0;
  width: 8px;
  height: 8px;
  border-radius: ${radii.full};
  background: ${({ color }) => color ?? "transparent"};
`;

export const Name = styled.span`
  flex: 1;
  color: ${colors.textMuted};
`;

export const Value = styled.span`
  margin-left: ${spacing.sm};
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
`;
