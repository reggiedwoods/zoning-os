import { ApiError } from "../api/client";
import ui from "./ui.module.css";

export function ErrorState({ error }: { error: Error | null }) {
  const requestId = error instanceof ApiError ? error.requestId : null;
  return (
    <div className={ui.alert} role="alert">
      <p>{error?.message ?? "Something went wrong."}</p>
      {requestId && <p className={ui.meta}>Request ID: {requestId}</p>}
    </div>
  );
}
