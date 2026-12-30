import styled from "@emotion/styled";
import { Link } from "react-router-dom";
import {
  colors,
  focusOutline,
  spacing,
  radii,
  transitions,
  typography,
  breakpoints,
} from "../../constants/styling";

export const Panel = styled.ul`
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(0, 1fr);
  gap: 1px;
  flex-shrink: 0;
  overflow: hidden;
  list-style: none;
  border: 1px solid ${colors.border};
  border-radius: ${radii.lg};
  background: ${colors.border};

  &:has(> :only-child) {
    width: calc(100% / 3);
  }

  ${breakpoints.phone} {
    grid-auto-flow: row;

    &:has(> :only-child) {
      width: 100%;
    }
  }

  @media (prefers-contrast: more) {
    border-color: ${colors.textMuted};
    background: ${colors.textMuted};
  }
`;

export const Item = styled.li`
  display: flex;
  background: ${colors.surface};

  &:first-of-type > a {
    border-radius: ${radii.lg} 0 0 ${radii.lg};
  }

  &:last-of-type > a {
    border-radius: 0 ${radii.lg} ${radii.lg} 0;
  }

  &:only-of-type > a {
    border-radius: ${radii.lg};
  }

  ${breakpoints.phone} {
    &:first-of-type > a {
      border-radius: ${radii.lg} ${radii.lg} 0 0;
    }

    &:last-of-type > a {
      border-radius: 0 0 ${radii.lg} ${radii.lg};
    }

    &:only-of-type > a {
      border-radius: ${radii.lg};
    }
  }
`;

export const ItemIcon = styled.span`
  grid-area: icon;
  display: flex;
  font-size: ${typography.fontSize.xl};
  color: ${colors.accent};
`;

export const ItemHeader = styled.div`
  grid-area: header;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: ${spacing.md};

  svg {
    flex-shrink: 0;
    font-size: ${typography.fontSize.xs};
    color: ${colors.textMuted};
    transition: ${transitions.base};
  }
`;

export const ItemTitle = styled.h3`
  font-size: ${typography.fontSize.base};
  font-weight: ${typography.fontWeight.bold};
  line-height: ${typography.lineHeight.tight};
  letter-spacing: -0.005em;
  color: ${colors.textPrimary};
`;

export const ItemDescription = styled.p`
  grid-area: description;
  max-width: 52ch;
  font-size: ${typography.fontSize.sm};
  line-height: ${typography.lineHeight.normal};
  text-wrap: pretty;
  color: ${colors.textMuted};
`;

export const ItemLink = styled(Link)`
  display: grid;
  grid-template-areas:
    "icon"
    "header"
    "description";
  align-content: start;
  gap: ${spacing.sm};
  width: 100%;
  padding: ${spacing.lg};
  color: inherit;
  text-decoration: none;
  transition: ${transitions.base};

  > span {
    margin-bottom: ${spacing.sm};
  }

  @media (hover: hover) {
    &:hover {
      background: ${colors.surfaceAlt};
    }

    &:hover > div svg {
      transform: translateX(3px);
      color: ${colors.accent};
    }
  }

  &:active {
    background: ${colors.border};
    transition-duration: 0s;
  }

  &:focus-visible {
    outline: ${focusOutline};
    outline-offset: -2px;
  }

  @media (prefers-reduced-motion: reduce) {
    &:hover > div svg {
      transform: none;
    }
  }

  ${breakpoints.phone} {
    grid-template-columns: auto 1fr;
    grid-template-areas:
      "icon header"
      "icon description";
    gap: ${spacing.xs} ${spacing.md};
    padding: ${spacing.md};

    > span {
      margin: 0;
    }
  }
`;
