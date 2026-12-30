export const colors = {
  background: "#000000",
  surface: "#111111",
  surfaceAlt: "#1a1a1a",
  accent: "#ff8c00",
  textPrimary: "#f5f5f5",
  textMuted: "#aaaaaa",
  textBlack: "#000000",
  border: "#2a2a2a",
  error: "#ff4d4d",
  success: "#00ff88",
  warning: "#ffaa00",
  info: "#00bfff",

  categories: {
    Food: "#ff8c00",
    "Health & Fitness": "#4caf50",
    Travel: "#2196f3",
    Transport: "#ff5252",
    Shopping: "#ffca28",
    Entertainment: "#00bcd4",
    Career: "#9c27b0",
    Bills: "#795548",
    Other: "#7e6affff",
    "Own Transfers": "#9e9e9e",
  } as Record<string, string>,

  newCategories: ["#e91e63", "#009688", "#5c6bc0", "#9e9d24", "#d84315"],

  charts: {
    weightLine: "#ff8c00",

    calories: "#ff8c00",
    protein: "#4caf50",
    carbs: "#2196f3",
    fat: "#ff5252",
    fiber: "#ffca28",

    ma7: "#00bcd4",
    ma30: "#9c27b0",
    ma90: "#795548",

    profit: "#82ca9d",
    loss: "#ff6961",

    pie: [
      "#00bcd4",
      "#4caf50",
      "#ff5252",
      "#ffca28",
      "#ff8c00",
      "#2196f3",
      "#9c27b0",
      "#795548",
    ],

    baseline: "#ff8c00",
    p5: "#4caf50",
    p25: "#2196f3",
    p50: "#ff5252",
    p75: "#9c27b0",
    p95: "#ffca28",

    primary: "#ff8c00",
    secondary: "#4caf50",

    grid: "#2a2a2a",
    axis: "#aaaaaa",
    tooltipBg: "#111111",
    tooltipText: "#f5f5f5",
  },
};

export const spacing = {
  xxs: "0.125rem",
  xs: "0.25rem",
  sm: "0.5rem",
  smd: "0.75rem",
  md: "1rem",
  lg: "1.5rem",
  xl: "2rem",
  xxl: "3rem",
};

export const radii = {
  md: "0.5rem",
  lg: "1rem",
  full: "9999px",
};

export const controls = {
  height: "36px",
  small: "28px",
  phone: "44px",
  phoneSmall: "40px",
};

export const shadows = {
  none: "none",
  soft: "0 0 10px rgba(255, 140, 0, 0.2)",
};

export const typography = {
  fontFamily: `"Inter", "Segoe UI", "Roboto", sans-serif`,
  fontSize: {
    xs: "0.75rem",
    sm: "0.875rem",
    base: "1rem",
    lg: "1.25rem",
    xl: "1.5rem",
    xxl: "2.5rem",
  },
  fontWeight: {
    medium: 500,
    bold: 700,
  },
  lineHeight: {
    tight: 1.2,
    normal: 1.5,
  },
};

export const transitions = {
  base: "all 0.2s ease-out",
};

export const focusOutline = `2px solid ${colors.accent}`;

export const breakpoints = {
  phone: "@media (max-width: 768px)",
  laptop: "@media (max-width: 1200px)",
};

export const containers = {
  tight: "@container (max-width: 620px)",
  narrow: "@container (max-width: 750px)",
  medium: "@container (max-width: 1000px)",
};

export const chartStyles = {
  height: 300,
  grid: {
    strokeDasharray: "3 3",
    stroke: colors.charts.grid,
  },
  axis: {
    stroke: colors.charts.axis,
    label: {
      angle: -90,
      position: "insideLeft" as const,
      offset: 0,
      fill: colors.charts.axis,
      style: { fontSize: typography.fontSize.xs },
    },
  },
  tooltip: {
    backgroundColor: colors.charts.tooltipBg,
    border: `1px solid ${colors.border}`,
    borderRadius: radii.md,
    padding: spacing.sm,
    color: colors.charts.tooltipText,
    fontSize: typography.fontSize.sm,
  },
  legend: {
    iconType: "circle" as const,
    itemSorter: () => 0,
    wrapperStyle: { fontSize: typography.fontSize.sm },
  },
};
