import { render, screen } from "@testing-library/react";
import { ApiError } from "./api/client";
import { shouldRetry } from "./AppProviders";
import { ErrorBoundary } from "./components/ErrorBoundary";

describe("shouldRetry", () => {
  it("does not retry 4xx responses", () => {
    expect(shouldRetry(0, new ApiError(404, "not_found", "", null))).toBe(false);
  });

  it("retries other failures twice", () => {
    const error = new ApiError(503, "x", "", null);
    expect(shouldRetry(0, error)).toBe(true);
    expect(shouldRetry(2, error)).toBe(false);
    expect(shouldRetry(1, new Error("network"))).toBe(true);
  });
});

function Broken(): never {
  throw new Error("render failure");
}

describe("ErrorBoundary", () => {
  it("shows a message instead of a blank page", () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    render(
      <ErrorBoundary>
        <Broken />
      </ErrorBoundary>,
    );
    expect(screen.getByRole("alert")).toHaveTextContent(/please reload/i);
  });
});
