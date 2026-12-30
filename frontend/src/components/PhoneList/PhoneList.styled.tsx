import styled from "@emotion/styled";
import { colors, focusOutline, spacing, typography } from "../../constants/styling";

export const DetailList = styled.dl`
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: ${spacing.xs} ${spacing.md};
  font-size: ${typography.fontSize.sm};

  dt {
    color: ${colors.textMuted};
  }

  dd {
    text-align: right;
    overflow-wrap: anywhere;
  }

  dd > button {
    margin-left: auto;
  }
`;

export const List = styled.div<{ scrollable?: boolean }>`
  max-height: ${({ scrollable }) => (scrollable ? "60dvh" : "none")};
  overflow-y: ${({ scrollable }) => (scrollable ? "auto" : "visible")};
  font-variant-numeric: tabular-nums;

  > p {
    padding: ${spacing.sm} 0;
    font-size: ${typography.fontSize.sm};
    color: ${colors.textMuted};
  }

  details {
    border-bottom: 1px solid ${colors.border};
  }

  summary {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto auto;
    align-items: center;
    gap: ${spacing.sm};
    min-height: 56px;
    padding: ${spacing.sm} 0;
    list-style: none;
    cursor: pointer;
  }

  summary::-webkit-details-marker {
    display: none;
  }

  summary:focus-visible {
    outline: ${focusOutline};
    outline-offset: -2px;
  }

  summary > svg {
    color: ${colors.textMuted};
  }

  details[open] > summary > svg {
    transform: rotate(180deg);
  }
`;

export const ItemDetails = styled(DetailList)`
  padding-bottom: ${spacing.md};
`;

export const ItemText = styled.span`
  display: flex;
  flex-direction: column;
  gap: ${spacing.xxs};
  min-width: 0;

  > span {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  > small {
    font-size: ${typography.fontSize.sm};
    color: ${colors.textMuted};
  }
`;

export const ItemValue = styled(ItemText)`
  align-items: flex-end;
`;
