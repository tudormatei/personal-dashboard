import styled from "@emotion/styled";
import {
  breakpoints,
  colors,
  controls,
  focusOutline,
  radii,
  spacing,
  transitions,
  typography,
} from "../../constants/styling";

export const DateField = styled.div`
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: ${spacing.sm};
  min-width: 136px;
  height: ${controls.height};
  padding: 0 ${spacing.smd};
  border: 1px solid ${colors.border};
  border-radius: ${radii.md};
  background-color: ${colors.surfaceAlt};
  color: ${colors.textPrimary};
  font-size: ${typography.fontSize.sm};
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  transition: ${transitions.base};

  > svg {
    flex-shrink: 0;
    color: ${colors.textMuted};
  }

  &:hover {
    border-color: ${colors.accent};
  }

  &:focus-within {
    outline: ${focusOutline};
    outline-offset: -1px;
  }

  ${breakpoints.phone} {
    min-width: 0;
    height: ${controls.phone};
    padding: 0 ${spacing.sm};
    font-size: ${typography.fontSize.base};
  }
`;

export const NativeDateInput = styled.input`
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  opacity: 0;
  cursor: pointer;
`;
