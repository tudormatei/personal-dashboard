import styled from "@emotion/styled";
import {
  breakpoints,
  colors,
  controls,
  focusOutline,
  radii,
  spacing,
  typography,
} from "../../constants/styling";

export const FilterForm = styled.form`
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: ${spacing.sm};
  flex-shrink: 0;
`;

export const CustomRange = styled.div`
  display: flex;
  flex-direction: row-reverse;
  gap: ${spacing.sm};
  margin-left: auto;

  ${breakpoints.phone} {
    flex-flow: row wrap;
    width: 100%;

    > button {
      flex: 1 0 auto;
    }
  }
`;

export const DateFields = styled.div`
  display: flex;
  align-items: center;
  height: ${controls.height};
  padding: ${spacing.xxs};
  border: 1px solid ${colors.border};
  border-radius: ${radii.md};
  background: ${colors.surface};

  > svg {
    flex-shrink: 0;
    color: ${colors.textMuted};
  }

  > div {
    height: 100%;
    border: none;
    border-radius: calc(${radii.md} - ${spacing.xxs});
    background: transparent;
  }

  > div:hover {
    background: ${colors.surfaceAlt};
  }

  > div:focus-within {
    outline: none;
    background: ${colors.accent}20;
    color: ${colors.accent};
  }

  > div:has(:focus-visible) {
    outline: ${focusOutline};
    outline-offset: -1px;
  }

  ${breakpoints.phone} {
    flex: 1000 1 270px;
    min-width: 0;
    height: ${controls.phone};

    > div {
      flex: 1 1 0;
      font-size: ${typography.fontSize.sm};
    }
  }
`;
