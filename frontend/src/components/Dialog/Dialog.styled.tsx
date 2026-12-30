import styled from "@emotion/styled";
import { breakpoints, colors, radii, spacing } from "../../constants/styling";

export const StyledDialog = styled.dialog<{ maxWidth: number }>`
  width: calc(100% - 2 * ${spacing.md});
  max-width: ${({ maxWidth }) => maxWidth}px;
  max-height: calc(100dvh - 2 * ${spacing.xl});
  margin: auto;
  padding: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  border: 1px solid ${colors.border};
  border-radius: ${radii.lg};
  background-color: ${colors.surface};
  color: ${colors.textPrimary};
  outline: none;

  &::backdrop {
    background-color: rgba(0, 0, 0, 0.7);
  }

  ${breakpoints.phone} {
    max-height: calc(100dvh - 88px - env(safe-area-inset-top));
    margin-top: calc(72px + env(safe-area-inset-top));
  }
`;

export const DialogContent = styled.div`
  display: flex;
  flex-direction: column;
  gap: ${spacing.md};
  padding: ${spacing.lg};

  ${breakpoints.phone} {
    padding: ${spacing.md};
  }
`;
