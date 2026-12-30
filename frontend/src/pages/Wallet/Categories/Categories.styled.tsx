import styled from "@emotion/styled";

import { Actions } from "../../../components/Layout/Layout";
import {
  breakpoints,
  colors,
  controls,
  spacing,
  typography,
} from "../../../constants/styling";

export const NewName = styled.div`
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: ${spacing.sm};
`;

export const Examples = styled.div`
  min-height: ${4 * 40}px;

  ${breakpoints.phone} {
    min-height: 88px;

    tbody tr:nth-of-type(n + 2) {
      display: none;
    }
  }
`;

export const CategoryChoices = styled.div`
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  align-items: start;
  gap: ${spacing.sm} ${spacing.md};

  ${breakpoints.phone} {
    display: flex;
    flex-wrap: wrap;
    gap: ${spacing.sm};
  }
`;

export const Choices = styled(Actions)`
  ${breakpoints.phone} {
    display: contents;
  }
`;

export const ChoiceLabel = styled.div`
  display: flex;
  align-items: center;
  height: ${controls.small};

  ${breakpoints.phone} {
    display: none;
  }
`;

export const LastChoice = styled.span`
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: ${colors.textMuted};
  font-size: ${typography.fontSize.sm};
`;

export const WordsList = styled.div`
  th {
    position: sticky;
    top: 0;
    z-index: 1;
    background-color: ${colors.surface};
  }
`;
