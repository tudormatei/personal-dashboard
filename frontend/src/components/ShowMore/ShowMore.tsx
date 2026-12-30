import styled from "@emotion/styled";

import Button from "../Button/Button";

const Centered = styled.div`
  display: flex;
  justify-content: center;
`;

type ShowMoreProps = {
  remaining: number;
  onClick: () => void;
};

const ShowMore = ({ remaining, onClick }: ShowMoreProps) =>
  remaining > 0 && (
    <Centered>
      <Button variant="quiet" size="small" onClick={onClick}>
        Show More ({remaining})
      </Button>
    </Centered>
  );

export default ShowMore;
