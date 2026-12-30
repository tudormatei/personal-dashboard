import styled from "@emotion/styled";
import {
  breakpoints,
  colors,
  radii,
  spacing,
  typography,
} from "../../constants/styling";
import type { AlertType } from "../../types/types";

export const ToastRegion = styled.div`
  position: fixed;
  z-index: 2;
  bottom: ${spacing.lg};
  left: 50%;
  transform: translateX(-50%);
  width: max-content;
  max-width: calc(100vw - 2 * ${spacing.md});
  pointer-events: none;

  ${breakpoints.phone} {
    top: calc(10px + env(safe-area-inset-top));
    bottom: auto;
  }
`;

export const ToastMessage = styled.p<{ type: AlertType }>`
  padding: ${spacing.smd} ${spacing.md};
  border: 1px solid
    ${({ type }) => (type === "error" ? colors.charts.loss : colors.accent)};
  border-radius: ${radii.md};
  background-color: ${colors.surfaceAlt};
  color: ${colors.textPrimary};
  font-size: ${typography.fontSize.sm};
  overflow-wrap: anywhere;
`;
