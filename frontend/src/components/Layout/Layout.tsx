import styled from "@emotion/styled";
import { breakpoints, controls, spacing, transitions } from "../../constants/styling";

const tablet = "@media (min-width: 769px) and (max-width: 1200px)";

const busy = `
  transition: ${transitions.base};

  &[aria-busy="true"] {
    opacity: 0.5;
  }
`;

export const DashboardGrid = styled.div`
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(0, 1fr);
  gap: ${spacing.lg};

  &:has(> :nth-child(6)) {
    grid-auto-flow: row;
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  ${tablet} {
    &:has(> :nth-child(4):last-child) {
      grid-auto-flow: row;
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    &:has(> :nth-child(5):last-child) {
      grid-auto-flow: row;
      grid-template-columns: repeat(6, minmax(0, 1fr));

      > * {
        grid-column: span 2;
      }

      > :nth-child(n + 4) {
        grid-column: span 3;
      }
    }
  }

  ${breakpoints.phone} {
    &,
    &:has(> :nth-child(6)) {
      grid-auto-flow: row;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: ${spacing.sm};
    }

    > :last-child:nth-child(odd) {
      grid-column: 1 / -1;
    }
  }
`;

export const Section = styled.section`
  display: flex;
  flex-direction: column;
  gap: ${spacing.md};
  min-width: 0;
  ${busy}
`;

export const SplitGrid = styled.div<{ columns?: string }>`
  display: grid;
  grid-template-columns: ${({ columns = "3fr 2fr" }) =>
    columns.replace(/(\d+fr)/g, "minmax(0, $1)")};
  gap: ${spacing.lg};
  ${busy}

  ${breakpoints.laptop} {
    grid-template-columns: minmax(0, 1fr);
  }

  ${breakpoints.phone} {
    gap: ${spacing.md};
  }
`;

export const SectionHeader = styled.div`
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: ${spacing.md};
  min-height: ${controls.height};
  flex-shrink: 0;
`;

export const Actions = styled.div`
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: ${spacing.sm};
`;
