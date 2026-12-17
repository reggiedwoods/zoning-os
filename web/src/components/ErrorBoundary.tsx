import { Component, type ErrorInfo, type ReactNode } from "react";
import { logger } from "../utils/logger";
import ui from "./ui.module.css";

interface Props {
  children: ReactNode;
}

export class ErrorBoundary extends Component<Props, { failed: boolean }> {
  override state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  override componentDidCatch(error: Error, info: ErrorInfo) {
    logger.error("render_error", { name: error.name, stack: info.componentStack });
  }

  override render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div className={ui.alert} role="alert">
        Something went wrong displaying this page. Please reload.
      </div>
    );
  }
}
