import { Component, type ReactNode } from "react";

import Alert from "../Alert/Alert";

type ErrorBoundaryProps = {
  children: ReactNode;
};

type ErrorBoundaryState = {
  failed: boolean;
};

class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (this.state.failed)
      return (
        <div role="alert">
          <Alert text="This page crashed. Reload to try again." type="error" />
        </div>
      );

    return this.props.children;
  }
}

export default ErrorBoundary;
