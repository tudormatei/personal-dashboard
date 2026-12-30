import styled from "@emotion/styled";
import {
  colors,
  focusOutline,
  radii,
  spacing,
  transitions,
  typography,
} from "../../../constants/styling";
import { getCategoryColor, getTextColor } from "../../../utils/utils";

type CategoryCellProps = {
  category?: string;
};

export const CategoryCell = styled.span<CategoryCellProps>`
  display: inline-block;
  padding: ${spacing.xs} ${spacing.sm};
  border-radius: ${radii.md};
  background-color: ${({ category }) =>
    category ? getCategoryColor(category) : colors.surfaceAlt};
  color: ${({ category }) =>
    getTextColor(category ? getCategoryColor(category) : colors.surfaceAlt)};
  font-size: ${typography.fontSize.xs};
  border: 1px solid ${colors.border};
  white-space: nowrap;
`;

export const CategoryButton = styled(CategoryCell.withComponent("button"))`
  font-family: inherit;
  cursor: pointer;
  transition: ${transitions.base};

  &:hover {
    border-color: ${colors.textPrimary};
  }

  &:focus-visible {
    outline: ${focusOutline};
    outline-offset: 2px;
  }
`;

export const FullDescription = styled.p`
  color: ${colors.textPrimary};
  font-size: ${typography.fontSize.sm};
  overflow-wrap: anywhere;
`;

export const Pagination = styled.div`
  display: flex;
  align-items: center;
  justify-content: center;
  gap: ${spacing.smd};
  color: ${colors.textMuted};
  font-size: ${typography.fontSize.sm};
  font-variant-numeric: tabular-nums;
`;

export const SubcategoryCell = styled.span`
  display: inline-block;
  padding: ${spacing.xs} ${spacing.sm};
  border-radius: ${radii.md};
  color: ${colors.textMuted};
  font-size: ${typography.fontSize.xs};
  border: 1px dashed ${colors.border};
  white-space: nowrap;
`;
