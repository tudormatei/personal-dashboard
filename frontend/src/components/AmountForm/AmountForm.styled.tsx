import styled from "@emotion/styled";
import { breakpoints, spacing } from "../../constants/styling";

export const AmountFields = styled.form`
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: ${spacing.sm};

  > div {
    flex: 0 0 100px;
    min-width: 0;
  }

  ${breakpoints.phone} {
    gap: ${spacing.xs};
    contain: inline-size;

    > div {
      flex: 1 1 0;
    }
  }
`;
