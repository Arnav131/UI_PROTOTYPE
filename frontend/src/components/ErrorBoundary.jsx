import { Component } from "react";

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error, info) {
    if (typeof window !== "undefined" && typeof window.__REPORT_ERROR__ === "function") {
      window.__REPORT_ERROR__(error, info);
    } else if (import.meta.env.DEV) {
      console.error("Uncaught UI error:", error, info);
    }
  }

  handleReload = () => {
    window.location.reload();
  };

  render() {
    if (this.state.hasError) {
      return (
        <div
          className="loading-screen"
          style={{ gap: "1rem", padding: "2rem", textAlign: "center" }}
        >
          <h2 style={{ margin: 0 }}>Something went wrong</h2>
          <p style={{ maxWidth: 420, opacity: 0.75, margin: 0 }}>
            An unexpected error interrupted this view. Reloading usually fixes it.
          </p>
          <button className="btn-primary" onClick={this.handleReload}>
            Reload Page
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
