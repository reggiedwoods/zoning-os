import { logger } from "../utils/logger";
import type { ErrorResponse } from "./types";

let currentUserId: string | null = null;

export function setApiUser(userId: string | null): void {
  currentUserId = userId;
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string | null;

  constructor(status: number, code: string, message: string, requestId: string | null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }
}

interface RequestOptions {
  method?: "GET" | "POST";
  body?: unknown;
}

const NETWORK_MESSAGE =
  "Could not reach the server. Check your connection and try again.";
const SERVER_MESSAGE = "Something went wrong on our side. Please try again.";

function isErrorResponse(value: unknown): value is ErrorResponse {
  if (typeof value !== "object" || value === null || !("error" in value)) return false;
  const error: unknown = value.error;
  return (
    typeof error === "object" &&
    error !== null &&
    "code" in error &&
    typeof error.code === "string" &&
    "message" in error &&
    typeof error.message === "string"
  );
}

async function toApiError(response: Response): Promise<ApiError> {
  const envelope: unknown = await response.json().catch(() => null);
  const requestId =
    (isErrorResponse(envelope) ? envelope.error.request_id : null) ??
    response.headers.get("X-Request-ID");
  const apiError =
    isErrorResponse(envelope) && response.status < 500
      ? new ApiError(
          response.status,
          envelope.error.code,
          envelope.error.message,
          requestId,
        )
      : new ApiError(
          response.status,
          isErrorResponse(envelope) ? envelope.error.code : "server_error",
          isErrorResponse(envelope) && response.status >= 502
            ? envelope.error.message
            : SERVER_MESSAGE,
          requestId,
        );
  logger.error("api_error", {
    status: apiError.status,
    code: apiError.code,
    request_id: requestId,
  });
  return apiError;
}

export async function api<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = {};
  if (currentUserId) headers["X-User-Id"] = currentUserId;
  if (options.body !== undefined) headers["Content-Type"] = "application/json";

  let response: Response;
  try {
    response = await fetch(new URL(`/api/v1${path}`, window.location.origin), {
      method: options.method ?? "GET",
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
    });
  } catch (cause) {
    logger.error("network_error", { path, cause: String(cause) });
    throw new ApiError(0, "network_error", NETWORK_MESSAGE, null);
  }

  if (!response.ok) throw await toApiError(response);
  return (await response.json()) as T;
}
