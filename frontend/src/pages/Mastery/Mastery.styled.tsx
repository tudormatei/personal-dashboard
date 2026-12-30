import styled from "@emotion/styled";
import { Field } from "../../components/EditForm/EditForm.styled";
import { spacing } from "../../constants/styling";

export const LogDate = styled(Field)`
  flex-direction: row;
  align-items: center;
  gap: ${spacing.sm};
  white-space: nowrap;
`;
