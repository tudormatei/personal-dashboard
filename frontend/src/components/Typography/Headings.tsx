import styled from "@emotion/styled";
import { colors, typography } from "../../constants/styling";

export const HiddenH1 = styled.h1`
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
`;

export const SubHeader = styled.h2`
  font-size: ${typography.fontSize.base};
  font-weight: ${typography.fontWeight.medium};
  color: ${colors.textMuted};
`;
