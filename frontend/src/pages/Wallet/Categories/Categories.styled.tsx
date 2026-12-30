import styled from "@emotion/styled";

import { Actions } from "../../../components/Layout/Layout";
import {
  breakpoints,
  colors,
  controls,
  spacing,
  typography,
} from "../../../constants/styling";
import { getCategoryColor } from "../../../utils/utils";

export const NewName = styled.div`
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: ${spacing.sm};
`;

export const Matches = styled.div`
  height: 160px;
  overflow-y: auto;

  > div {
    overflow: visible;
  }

  th {
    position: sticky;
    top: 0;
    z-index: 1;
    white-space: nowrap;
    background-color: ${colors.surface};
  }

  @media (max-height: 760px) {
    height: 120px;
  }

  ${breakpoints.phone} {
    height: 104px;

    tbody tr:nth-of-type(n + 2) {
      display: none;
    }

    td {
      height: 64px;
    }

    .truncate > span {
      display: -webkit-box;
      overflow: hidden;
      overflow-wrap: anywhere;
      white-space: normal;
      line-height: 1.4;
      -webkit-box-orient: vertical;
      -webkit-line-clamp: 2;
    }
  }
`;

export const CategoryDot = styled.span<{ category: string }>`
  display: none;
  width: 8px;
  height: 8px;
  margin-right: ${spacing.sm};
  border-radius: 50%;
  background-color: ${({ category }) => getCategoryColor(category)};

  ${breakpoints.phone} {
    display: inline-block;
  }
`;

export const StickyActions = styled(Actions)`
  position: sticky;
  bottom: 0;
  z-index: 1;
  padding: ${spacing.sm} 0;
  margin: -${spacing.sm} 0;
  background-color: ${colors.surface};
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

  ${breakpoints.phone} {
    flex-basis: 100%;
    order: -1;
    min-height: 1.5em;
  }
`;

export const WordsList = styled.div`
  th {
    position: sticky;
    top: 0;
    z-index: 1;
    background-color: ${colors.surface};
  }
`;
