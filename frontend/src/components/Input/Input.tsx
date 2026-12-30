import { type InputHTMLAttributes, type FC } from "react";
import { StyledInputWrapper, StyledInput } from "./Input.styled";

type InputProps = {
  minWidth?: number;
  maxWidth?: number;
} & Pick<
  InputHTMLAttributes<HTMLInputElement>,
  | "onChange"
  | "onKeyDown"
  | "name"
  | "id"
  | "autoFocus"
  | "defaultValue"
  | "value"
  | "disabled"
  | "type"
  | "placeholder"
  | "onClick"
  | "onFocus"
> &
  InputHTMLAttributes<HTMLInputElement>;

const Input: FC<InputProps> = ({ ...props }) => {
  return (
    <>
      <StyledInputWrapper>
        <StyledInput
          inputMode={props.type === "number" ? "decimal" : undefined}
          onFocus={
            props.type === "number" ? (e) => e.target.select() : undefined
          }
          {...props}
        />
      </StyledInputWrapper>
    </>
  );
};

export default Input;
