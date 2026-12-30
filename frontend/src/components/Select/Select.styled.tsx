import styled from "@emotion/styled";
import {
  breakpoints,
  colors,
  controls,
  focusOutline,
  spacing,
  radii,
  shadows,
  transitions,
  typography,
} from "../../constants/styling";

export const Dropdown = styled.div<{ disabled?: boolean }>`
  position: relative;
  user-select: none;
  cursor: ${({ disabled }) => (disabled ? "not-allowed" : "pointer")};
`;

export const Selected = styled.div<{ disabled?: boolean }>`
  height: ${controls.height};
  padding: 0 ${spacing.smd};
  border-radius: ${radii.md};
  border: 1px solid ${colors.border};
  background: ${({ disabled }) =>
    disabled ? colors.surface : colors.surfaceAlt};
  color: ${({ disabled }) =>
    disabled ? colors.textMuted : colors.textPrimary};
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: ${spacing.sm};
  font-size: ${typography.fontSize.sm};
  transition: ${transitions.base};

  span:first-of-type {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &:focus-visible {
    outline: ${focusOutline};
    outline-offset: -1px;
  }

  ${breakpoints.phone} {
    height: ${controls.phone};
    font-size: ${typography.fontSize.base};
  }

  &:hover {
    border-color: ${({ disabled }) =>
      disabled ? colors.border : colors.accent};
  }
`;

export const Arrow = styled.span<{ open: boolean }>`
  border-left: 5px solid transparent;
  border-right: 5px solid transparent;
  border-top: ${({ open }) =>
    open ? "none" : `5px solid ${colors.textPrimary}`};
  border-bottom: ${({ open }) =>
    open ? `5px solid ${colors.textPrimary}` : "none"};
  transition: ${transitions.base};
`;

export const OptionsList = styled.div`
  position: absolute;
  top: calc(100% + ${spacing.xs});
  width: 100%;
  border-radius: ${radii.md};
  background: ${colors.surfaceAlt};
  box-shadow: ${shadows.soft};
  max-height: 200px;
  overflow-y: auto;
  z-index: 100;

  dialog & {
    max-height: 144px;
  }

  &::-webkit-scrollbar {
    width: 8px;
  }

  &::-webkit-scrollbar-track {
    background: ${colors.surfaceAlt};
    border-radius: ${radii.md};
  }

  &::-webkit-scrollbar-thumb {
    background-color: ${colors.surface};
    border-radius: ${radii.md};
    border: 2px solid ${colors.surfaceAlt};
  }

  &::-webkit-scrollbar-thumb:hover {
    background-color: ${colors.surface};
    opacity: 0.8;
  }

  scrollbar-width: thin;
  scrollbar-color: ${colors.surface} ${colors.surfaceAlt};
`;

export const OptionItem = styled.div<{ selected?: boolean; highlighted?: boolean }>`
  padding: ${spacing.sm} ${spacing.smd};
  font-size: ${typography.fontSize.sm};
  cursor: pointer;
  background: ${({ selected }) =>
    selected ? colors.accent + "30" : "transparent"};
  outline: ${({ highlighted }) =>
    highlighted ? `1px solid ${colors.accent}` : "none"};
  outline-offset: -1px;
  color: ${colors.textPrimary};

  &:hover {
    background: ${colors.accent + "20"};
  }

  ${breakpoints.phone} {
    padding: ${spacing.smd};
    font-size: ${typography.fontSize.base};
  }
`;
