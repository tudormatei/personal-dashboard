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

export const Segments = styled.div`
  display: flex;
  gap: ${spacing.xxs};
  height: ${controls.height};
  padding: ${spacing.xxs};
  border: 1px solid ${colors.border};
  border-radius: ${radii.md};
  background: ${colors.surface};

  ${breakpoints.phone} {
    width: 100%;
    height: ${controls.phone};
  }
`;

export const SegmentButton = styled.button`
  min-width: 48px;
  padding: 0 ${spacing.smd};
  border: none;
  border-radius: calc(${radii.md} - ${spacing.xxs});
  background: transparent;
  color: ${colors.textMuted};
  font-family: inherit;
  font-size: ${typography.fontSize.sm};
  font-weight: ${typography.fontWeight.medium};
  cursor: pointer;
  transition: ${transitions.base};

  &:disabled {
    cursor: not-allowed;
  }

  @media (hover: hover) {
    &:not(:disabled):hover {
      color: ${colors.textPrimary};
    }
  }

  &[aria-pressed="true"] {
    background: ${colors.accent}20;
    color: ${colors.accent};
  }

  &:focus-visible {
    outline: ${focusOutline};
    outline-offset: -1px;
  }

  ${breakpoints.phone} {
    flex: 1 1 0;
    min-width: 0;
    padding: 0;
  }
`;
