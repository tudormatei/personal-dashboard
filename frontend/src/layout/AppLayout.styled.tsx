import styled from "@emotion/styled";
import { Link } from "react-router-dom";
import {
  colors,
  focusOutline,
  radii,
  spacing,
  typography,
  shadows,
  breakpoints,
  transitions,
} from "../constants/styling";

const shortScreen = "@media (min-width: 769px) and (max-height: 520px)";

export const LayoutContainer = styled.div`
  display: flex;
  height: 100dvh;
  width: 100%;
  background-color: ${colors.background};
  color: ${colors.textPrimary};
  font-family: ${typography.fontFamily};
  overflow: hidden;
  padding: env(safe-area-inset-top) env(safe-area-inset-right) 0
    env(safe-area-inset-left);

  ${breakpoints.phone} {
    flex-direction: column;
  }
`;

export const Sidebar = styled.nav`
  display: flex;
  flex-direction: column;
  width: 184px;
  background-color: ${colors.surface};
  border-right: 1px solid ${colors.border};
  padding: ${spacing.md} ${spacing.smd};
  gap: ${spacing.sm};
  flex-shrink: 0;
  overflow-y: auto;
  scrollbar-width: none;

  ${shortScreen} {
    width: 80px;
    gap: 0;
    padding: ${spacing.sm} ${spacing.xs};
  }

  ${breakpoints.phone} {
    position: relative;
    z-index: 1;
    flex-direction: row;
    justify-content: space-around;
    align-items: center;
    width: 100%;
    height: 64px;
    padding: 0 ${spacing.sm};
    border-right: none;
    border-bottom: 1px solid ${colors.border};
    overflow: visible;
    gap: 0;
  }
`;

export const Separator = styled.div`
  height: 1px;
  background-color: ${colors.charts.grid};
  margin: ${spacing.sm} ${spacing.smd};
  flex-shrink: 0;

  ${breakpoints.phone} {
    display: none;
  }

  ${shortScreen} {
    display: none;
  }
`;

type SidebarItemProps = {
  active: boolean;
};

export const SidebarItem = styled(Link, {
  shouldForwardProp: (prop) => prop !== "active",
})<SidebarItemProps>`
  display: flex;
  align-items: center;
  gap: ${spacing.smd};
  height: 44px;
  padding: 0 ${spacing.smd};
  flex-shrink: 0;
  border-radius: ${radii.md};
  color: ${({ active }) => (active ? colors.accent : colors.textMuted)};
  background-color: ${({ active }) =>
    active ? colors.surfaceAlt : "transparent"};
  text-decoration: none;
  transition: ${transitions.base};
  cursor: pointer;

  &:focus-visible {
    outline: ${focusOutline};
    outline-offset: -2px;
  }

  @media (hover: hover) {
    &:hover {
      color: ${colors.accent};
      background-color: ${colors.surfaceAlt};
      box-shadow: ${shadows.soft};
    }
  }

  ${shortScreen} {
    flex-direction: column;
    justify-content: center;
    gap: ${spacing.xxs};
    height: 41px;
    padding: 0;
  }

  ${breakpoints.phone} {
    position: relative;
    flex: 1 1 0;
    justify-content: center;
    max-width: 48px;
    height: 48px;
    padding: 0;
    background-color: transparent;

    &:first-of-type > span {
      left: 0;
      transform: none;
    }

    &:last-of-type > span {
      right: 0;
      left: auto;
      transform: none;
    }
  }
`;

export const SidebarLabel = styled("span", {
  shouldForwardProp: (prop) => prop !== "active",
})<SidebarItemProps>`
  font-size: ${typography.fontSize.sm};
  font-weight: ${typography.fontWeight.medium};
  white-space: nowrap;

  ${shortScreen} {
    display: ${({ active }) => (active ? "block" : "none")};
    font-size: ${typography.fontSize.xs};
    line-height: 1;
  }

  ${breakpoints.phone} {
    display: ${({ active }) => (active ? "block" : "none")};
    position: absolute;
    top: 45px;
    left: 50%;
    transform: translateX(-50%);
    padding: ${spacing.xxs} ${spacing.sm};
    border: 1px solid ${colors.border};
    border-radius: ${radii.full};
    background-color: ${colors.surfaceAlt};
    font-size: ${typography.fontSize.xs};
    line-height: 1.2;
  }
`;

export const ContentArea = styled.main`
  background-color: ${colors.background};
  background: ${colors.background};
  color: ${colors.textPrimary};
  padding: ${spacing.xxl};
  height: 100%;
  width: 100%;
  font-family: ${typography.fontFamily};
  display: flex;
  flex-direction: column;
  gap: ${spacing.lg};
  overflow-x: hidden;
  overflow-y: auto;

  &::-webkit-scrollbar {
    width: 0;
    height: 0;
  }
  scrollbar-width: none;
  -ms-overflow-style: none;

  ${breakpoints.phone} {
    padding: ${spacing.md} ${spacing.md}
      calc(${spacing.md} + env(safe-area-inset-bottom));
    gap: ${spacing.md};
  }
`;
