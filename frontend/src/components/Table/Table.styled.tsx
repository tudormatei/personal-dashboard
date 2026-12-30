import styled from "@emotion/styled";
import {
  breakpoints,
  colors,
  containers,
  controls,
  radii,
  spacing,
  typography,
} from "../../constants/styling";

type TableScrollProps = {
  scrollable?: boolean;
};

export const TableScroll = styled.div<TableScrollProps>`
  container-type: inline-size;
  overflow: auto;
  max-height: ${({ scrollable }) => (scrollable ? "400px" : "none")};

  &::-webkit-scrollbar {
    width: 8px;
  }

  &::-webkit-scrollbar-track {
    background: ${colors.background};
    border-radius: ${radii.md};
  }

  &::-webkit-scrollbar-thumb {
    background-color: ${colors.surfaceAlt};
    border-radius: ${radii.md};
    border: 2px solid ${colors.background};
  }

  &::-webkit-scrollbar-thumb:hover {
    background-color: ${colors.surfaceAlt};
    opacity: 0.8;
  }

  scrollbar-width: thin;
  scrollbar-color: ${colors.surfaceAlt} ${colors.background};
`;

export const StyledTable = styled.table`
  width: 100%;
  border-collapse: collapse;
  color: ${colors.textPrimary};
  font-family: ${typography.fontFamily};
  font-size: ${typography.fontSize.sm};
  font-variant-numeric: tabular-nums;

  th,
  td {
    height: 40px;
    padding: 0 ${spacing.sm};
    text-align: left;
    white-space: nowrap;
    border-bottom: 1px solid ${colors.border};
  }

  th {
    color: ${colors.textMuted};
    font-weight: ${typography.fontWeight.medium};
  }

  .number,
  .action {
    text-align: right;
  }

  .action {
    width: 1px;

    > button {
      margin-left: auto;
    }
  }

  .wrap {
    white-space: normal;
    overflow-wrap: break-word;
  }

  .truncate {
    width: 100%;
    max-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .empty {
    color: ${colors.textMuted};
  }

  small {
    display: block;
    font-size: ${typography.fontSize.xs};
    color: ${colors.textMuted};
  }

  tbody tr:hover {
    background-color: ${colors.surface};
  }

  tfoot td {
    border-bottom: none;
    color: ${colors.textMuted};
  }

  input {
    height: ${controls.small};
    padding: 0 ${spacing.sm};
    appearance: textfield;
  }

  input[type="number"] {
    text-align: right;
  }

  input::-webkit-inner-spin-button {
    appearance: none;
  }

  ${containers.medium} {
    .widest {
      display: none;
    }
  }

  ${containers.narrow} {
    .wider {
      display: none;
    }
  }

  ${containers.tight} {
    th {
      white-space: normal;
    }
  }

  ${breakpoints.phone} {
    th,
    td {
      padding: 0 ${spacing.xs};
    }

    td {
      height: 48px;
    }

    input {
      height: ${controls.phoneSmall};
    }

    .wide {
      display: none;
    }
  }

  @media (max-width: 360px) {
    font-size: ${typography.fontSize.xs};
  }
`;
