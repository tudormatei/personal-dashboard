import styled from "@emotion/styled";
import { colors, spacing, radii, typography } from "../../constants/styling";
import type { AlertType } from "../../types/types";

export const AlertContainer = styled.div<{ type: AlertType }>`
  padding: ${spacing.smd} ${spacing.md};
  border: 1px solid ${({ type }) => colors[type]};
  border-radius: ${radii.md};
  background: ${({ type }) => `${colors[type]}26`};
  color: ${({ type }) => colors[type]};
  font-size: ${typography.fontSize.sm};
  font-weight: ${typography.fontWeight.medium};
`;
