import { chartStyles, colors } from "../constants/styling";
import {
  formatAxisNumber,
  formatDateDayMonth,
  formatDateMonthYear,
} from "../utils/utils";
import { useIsPhone } from "./useIsPhone";

const LONG_RANGE_MS = 365 * 24 * 60 * 60 * 1000;

export const useChartStyles = () => {
  const isPhone = useIsPhone();
  const tick = { fontSize: 12 };
  const xAxis = {
    stroke: colors.charts.axis,
    minTickGap: isPhone ? 24 : 12,
    tick,
  };
  const activeDot = { r: isPhone ? 4 : 6 };

  return {
    margin: {
      top: 8,
      right: isPhone ? 8 : 16,
      left: isPhone ? 0 : 8,
      bottom: isPhone ? 0 : 8,
    },
    xAxis,
    dateAxis: (data: { date: string }[]) => {
      const first = Date.parse(data[0]?.date);
      const last = Date.parse(data[data.length - 1]?.date);
      const isLong = last - first > LONG_RANGE_MS;

      return {
        ...xAxis,
        dataKey: "date",
        minTickGap: isLong ? 48 : xAxis.minTickGap,
        tickFormatter: isLong ? formatDateMonthYear : formatDateDayMonth,
      };
    },
    yAxis: (label: string) => ({
      stroke: colors.charts.axis,
      width: isPhone ? 42 : 60,
      tick,
      tickCount: isPhone ? 4 : 6,
      tickFormatter: (value: number) => formatAxisNumber(value, isPhone),
      label: isPhone ? undefined : { ...chartStyles.axis.label, value: label },
    }),
    categoryAxis: {
      stroke: colors.charts.axis,
      type: "category" as const,
      width: isPhone ? 84 : 104,
      interval: 0,
      tick,
    },
    tooltip: {
      cursor: { stroke: colors.border, fill: colors.surfaceAlt },
    },
    line: {
      type: "monotone" as const,
      strokeWidth: isPhone ? 1.8 : 2,
      dot: { r: isPhone ? 2 : 4 },
      activeDot,
    },
    thinLine: {
      type: "monotone" as const,
      strokeWidth: isPhone ? 1.2 : 1.5,
      dot: false,
      activeDot,
    },
  };
};
