import styled from "@emotion/styled";

import { colors, spacing, typography } from "../../constants/styling";

export const Field = styled.label`
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  gap: ${spacing.xs};
  min-width: 0;
  font-size: ${typography.fontSize.sm};
  color: ${colors.textMuted};
`;

export const FormGrid = styled.form`
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: ${spacing.md};

  .full,
  > [role="alert"] {
    grid-column: 1 / -1;
  }

  .delete {
    margin-left: auto;
  }
`;
