import styled from "@emotion/styled";

import { colors, spacing } from "../../../constants/styling";

export const NewName = styled.div`
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: ${spacing.sm};
`;

export const WordsList = styled.div`
  th {
    position: sticky;
    top: 0;
    z-index: 1;
    background-color: ${colors.surface};
  }
`;
