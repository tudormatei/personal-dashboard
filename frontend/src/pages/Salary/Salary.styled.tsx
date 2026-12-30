import styled from "@emotion/styled";
import { Link } from "react-router-dom";

import {
  breakpoints,
  colors,
  focusOutline,
  radii,
  spacing,
  transitions,
  typography,
} from "../../constants/styling";

export const MonthsGrid = styled.div`
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: ${spacing.lg};
  width: 100%;

  ${breakpoints.phone} {
    gap: ${spacing.sm};
  }
`;

export const MonthCard = styled(Link)`
  color: inherit;
  text-decoration: none;
  background-color: ${colors.surface};
  border-radius: ${radii.lg};
  padding: ${spacing.md};
  display: flex;
  flex-direction: column;
  gap: ${spacing.sm};
  cursor: pointer;
  transition: ${transitions.base};

  &:hover {
    background-color: ${colors.surfaceAlt};
  }

  &:focus-visible {
    outline: ${focusOutline};
    outline-offset: 2px;
  }
`;

export const MonthCardLabel = styled.div`
  font-size: ${typography.fontSize.base};
  font-weight: ${typography.fontWeight.medium};
  color: ${colors.textPrimary};
  display: flex;
  align-items: center;
  gap: ${spacing.sm};
  overflow-wrap: anywhere;
`;

export const CurrentBadge = styled.span`
  font-size: ${typography.fontSize.xs};
  font-weight: ${typography.fontWeight.medium};
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: ${colors.accent};
  border: 1px solid ${colors.accent};
  border-radius: ${radii.full};
  padding: 0 ${spacing.sm};
  white-space: nowrap;
  overflow-wrap: normal;
`;

export const MonthCardSalary = styled.div`
  font-size: ${typography.fontSize.lg};
  font-weight: ${typography.fontWeight.bold};
  color: ${colors.textPrimary};
  font-variant-numeric: tabular-nums;
`;

export const MonthCardStats = styled.div`
  display: flex;
  flex-direction: column;
  gap: ${spacing.xxs};
  margin-top: ${spacing.xs};
  padding-top: ${spacing.sm};
  border-top: 1px solid ${colors.border};
  font-size: ${typography.fontSize.sm};
  color: ${colors.textMuted};
`;

export const BudgetFields = styled.div`
  display: grid;
  grid-template-columns: 2fr 1fr 1fr;
  gap: ${spacing.md};

  ${breakpoints.phone} {
    grid-template-columns: 2fr 1.4fr 1fr;
    gap: ${spacing.sm};
  }
`;

export const BudgetForm = styled.form`
  display: flex;
  flex-direction: column;
  gap: ${spacing.md};
`;
