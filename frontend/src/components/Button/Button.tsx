import type { ButtonHTMLAttributes, FC, ReactNode } from "react";
import {
  SpinnerWrapper,
  StyledButton,
  StyledSpinner,
  TextWrapper,
} from "./Button.styled";

type ButtonProps = {
  children: ReactNode;
  loading?: boolean;
  variant?: "primary" | "secondary" | "quiet";
  size?: "small";
} & Pick<
  ButtonHTMLAttributes<HTMLButtonElement>,
  "onClick" | "type" | "disabled"
> &
  ButtonHTMLAttributes<HTMLButtonElement>;

const Button: FC<ButtonProps> = ({
  children,
  loading,
  disabled,
  variant = "primary",
  size,
  ...props
}) => {
  const isDisabled = loading || disabled;

  return (
    <StyledButton
      disabled={isDisabled}
      variant={variant}
      small={size === "small"}
      aria-busy={loading}
      {...props}
    >
      <>
        {loading && (
          <SpinnerWrapper>
            <StyledSpinner />
          </SpinnerWrapper>
        )}
        <TextWrapper loading={loading}>{children}</TextWrapper>
      </>
    </StyledButton>
  );
};

export default Button;
