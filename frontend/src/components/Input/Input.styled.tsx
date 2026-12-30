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

export const StyledInputWrapper = styled.div`
  position: relative;
  display: flex;
  align-items: center;
`;

export const StyledInput = styled.input<{
  minWidth?: number;
  maxWidth?: number;
}>`
  flex: 1;
  width: 100%;
  height: ${controls.height};
  padding: 0 ${spacing.smd};
  font-family: ${typography.fontFamily};
  font-size: ${typography.fontSize.sm};
  min-width: ${({ minWidth }) => (minWidth ? `${minWidth}px` : undefined)};
  max-width: ${({ maxWidth }) => (maxWidth ? `${maxWidth}px` : undefined)};
  border: 1px solid ${colors.border};
  border-radius: ${radii.md};
  transition: ${transitions.base};
  background-color: ${colors.surfaceAlt};
  color: ${colors.textPrimary};

  &:focus-visible {
    outline: ${focusOutline};
    outline-offset: -1px;
  }

  &:disabled {
    background-color: ${colors.surface};
    color: ${colors.textMuted};
    cursor: not-allowed;
  }

  &::placeholder {
    color: ${colors.textMuted};
    opacity: 1;
  }

  &:not(:disabled):hover {
    border-color: ${colors.accent};
  }

  ${breakpoints.phone} {
    height: ${controls.phone};
    padding: 0 ${spacing.sm};
    font-size: ${typography.fontSize.base};
  }
`;
