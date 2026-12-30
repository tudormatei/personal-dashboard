import styled from "@emotion/styled";
import { StyledButton } from "../../components/Button/Button.styled";
import {
  colors,
  focusOutline,
  spacing,
  radii,
  shadows,
  transitions,
  typography,
  breakpoints,
} from "../../constants/styling";

export const DropArea = styled.label<{ dragging: boolean }>`
  position: relative;
  display: flex;
  flex: 1 0 auto;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: ${spacing.sm};
  min-height: 240px;
  padding: ${spacing.xl} ${spacing.md};
  border: 2px dashed
    ${({ dragging }) => (dragging ? colors.accent : colors.textMuted)};
  border-radius: ${radii.lg};
  background: ${({ dragging }) =>
    dragging ? `${colors.accent}1a` : colors.surface};
  text-align: center;
  cursor: pointer;
  transition: ${transitions.base};

  > svg {
    font-size: ${typography.fontSize.xxl};
    color: ${colors.accent};
  }

  > input {
    position: absolute;
    width: 1px;
    height: 1px;
    opacity: 0;
  }

  > input:focus-visible ~ strong {
    outline: ${focusOutline};
    outline-offset: 2px;
  }

  &:hover {
    border-color: ${colors.accent};
    box-shadow: ${shadows.soft};
  }

  &:active > strong {
    transform: scale(0.97);
  }

  @media (prefers-reduced-motion: reduce) {
    &:active > strong {
      transform: none;
    }
  }
`;

export const ChooseButton = styled(StyledButton.withComponent("strong"))`
  margin: ${spacing.sm} 0;
`;

export const HelperText = styled.span`
  font-size: ${typography.fontSize.sm};
  line-height: ${typography.lineHeight.normal};
  color: ${colors.textMuted};
`;

export const Panel = styled.ul`
  overflow: hidden;
  list-style: none;
  border: 1px solid ${colors.border};
  border-radius: ${radii.lg};
  background: ${colors.surface};

  > li + li {
    border-top: 1px solid ${colors.border};
  }
`;

export const PanelRow = styled.li`
  position: relative;
  display: grid;
  grid-template-columns: ${typography.fontSize.xl} minmax(0, 1fr) auto;
  align-items: center;
  gap: ${spacing.md};
  padding: ${spacing.md} ${spacing.lg};
  font-variant-numeric: tabular-nums;

  > svg {
    font-size: ${typography.fontSize.xl};
    color: ${colors.accent};
  }

  ${breakpoints.phone} {
    gap: ${spacing.sm};
    padding: ${spacing.md};
  }
`;

export const RowText = styled.div`
  display: flex;
  flex-direction: column;
  gap: ${spacing.xs};
  overflow-wrap: anywhere;

  strong {
    font-weight: ${typography.fontWeight.bold};
  }
`;

export const RowValue = styled.div`
  display: flex;
  align-items: center;
  gap: ${spacing.sm};
  font-size: ${typography.fontSize.sm};
  white-space: nowrap;

  > svg {
    color: ${colors.accent};
  }

  ${breakpoints.phone} {
    grid-column: 2 / -1;
  }
`;

export const Progress = styled.div`
  position: absolute;
  bottom: 0;
  left: 0;
  width: 100%;
  height: 3px;
  background: ${colors.accent};
  transform-origin: left;
  transition: ${transitions.base};
`;
