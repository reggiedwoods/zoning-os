import type { ReactNode } from "react";
import { ErrorState } from "./ErrorState";
import ui from "./ui.module.css";

interface Props<T> {
  query: {
    isPending: boolean;
    isError: boolean;
    error: Error | null;
    data: T | undefined;
  };
  children: (data: T) => ReactNode;
}

/** The one place that renders loading and error states for fetched data. */
export function QueryState<T>({ query, children }: Props<T>) {
  if (query.isPending) return <p className={ui.muted}>Loading…</p>;
  if (query.isError || query.data === undefined)
    return <ErrorState error={query.error} />;
  return <>{children(query.data)}</>;
}
