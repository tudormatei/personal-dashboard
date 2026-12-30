import type { JSX, ReactNode } from "react";
import {
  BarWrapper,
  BarFill,
  TickLabel,
  Container,
} from "./ProgressBar.styled";
import { SectionHeader } from "../Layout/Layout";
import { SubHeader } from "../Typography/Headings";
import { formatDate } from "../../utils/utils";

type ProgressBarProps = {
  progress: number;
  label?: string;
  goal?: string;
  current?: string;
  start?: string;
  goalDate?: string | null;
  unit?: string;
  action?: ReactNode;
};

const ProgressBar = ({
  progress,
  label,
  goal,
  current,
  start,
  goalDate,
  unit = "",
  action,
}: ProgressBarProps): JSX.Element => {
  const clampedProgress = Math.min(100, Math.max(0, progress));
  const eta = goalDate
    ? `ETA ${formatDate(goalDate)}`
    : "No ETA at the current trend";
  const status = clampedProgress === 100 ? "Goal reached" : eta;

  return (
    <>
      {label && (
        <SectionHeader>
          <SubHeader>{`${label} (${status})`}</SubHeader>
          {action}
        </SectionHeader>
      )}
      <Container>
        <BarWrapper>
          <BarFill progress={clampedProgress} />
          <TickLabel left={0}>
            <span className="tick" />
            {start} {unit}
          </TickLabel>
          <TickLabel left={clampedProgress} above>
            <span className="tick" />
            {current} {unit}
          </TickLabel>
          <TickLabel left={100}>
            <span className="tick" />
            {goal} {unit}
          </TickLabel>
        </BarWrapper>
      </Container>
    </>
  );
};

export default ProgressBar;
