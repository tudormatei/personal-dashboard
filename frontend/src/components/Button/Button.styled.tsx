import styled from "@emotion/styled";
import {
  breakpoints,
  colors,
  controls,
  focusOutline,
  spacing,
  radii,
  transitions,
  typography,
} from "../../constants/styling";

type ButtonVariant = "primary" | "secondary" | "quiet";

type StyledButtonProps = {
  disabled?: boolean;
  variant: ButtonVariant;
  small?: boolean;
};

const variants: Record<
  ButtonVariant,
  { color: string; background: string; hoverColor: string; hover: string }
> = {
  primary: {
    color: colors.textBlack,
    background: colors.accent,
    hoverColor: colors.textBlack,
    hover: `${colors.accent}d9`,
  },
  secondary: {
    color: colors.accent,
    background: `${colors.accent}20`,
    hoverColor: colors.accent,
    hover: `${colors.accent}38`,
  },
  quiet: {
    color: colors.textMuted,
    background: colors.surfaceAlt,
    hoverColor: colors.textPrimary,
    hover: colors.border,
  },
};

export const StyledButton = styled("button", {
  shouldForwardProp: (prop) => prop !== "small" && prop !== "variant",
})<StyledButtonProps>`
  position: relative;
  display: flex;
  justify-content: center;
  align-items: center;
  gap: ${spacing.sm};
  height: ${({ small }) => (small ? controls.small : controls.height)};
  padding: 0 ${({ small }) => (small ? spacing.smd : spacing.md)};
  font-family: inherit;
  font-size: ${typography.fontSize.sm};
  font-weight: ${typography.fontWeight.medium};
  border-radius: ${radii.md};
  cursor: ${({ disabled }) => (disabled ? "not-allowed" : "pointer")};
  transition: ${transitions.base};
  text-align: center;
  border: none;
  opacity: ${({ disabled }) => (disabled ? 0.5 : 1)};
  background: ${({ variant }) => variants[variant].background};
  color: ${({ variant }) => variants[variant].color};
  white-space: nowrap;

  @media (hover: hover) {
    &:not(:disabled):hover {
      background: ${({ variant }) => variants[variant].hover};
      color: ${({ variant }) => variants[variant].hoverColor};
    }
  }

  ${breakpoints.phone} {
    height: ${({ small }) => (small ? controls.phoneSmall : controls.phone)};
    padding: 0 ${({ small }) => (small ? spacing.smd : spacing.md)};
  }

  &:active {
    transform: ${({ disabled }) => (disabled ? "none" : "scale(0.97)")};
  }

  &:focus-visible {
    outline: ${focusOutline};
    outline-offset: 2px;
  }
`;

export const SpinnerWrapper = styled.span`
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
`;

export const StyledSpinner = styled.span`
  width: 16px;
  height: 16px;
  border: 3px solid currentColor;
  border-bottom-color: transparent;
  border-radius: 50%;
  display: inline-block;
  box-sizing: border-box;
  animation: rotation 1s linear infinite;

  @keyframes rotation {
    0% {
      transform: rotate(0deg);
    }
    100% {
      transform: rotate(360deg);
    }
  }
`;

export const TextWrapper = styled.span<{ loading?: boolean }>`
  opacity: ${({ loading }) => (loading ? 0 : 1)};
  display: inline-flex;
  align-items: center;
  justify-content: center;
`;
