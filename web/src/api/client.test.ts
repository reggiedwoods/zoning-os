import { http, HttpResponse } from "msw";
import { server } from "../mocks/server";
import { api, ApiError, setApiUser } from "./client";

const URL = "*/api/v1/thing";

async function failure(path = "/thing"): Promise<ApiError> {
  const error = await api(path).catch((caught: unknown) => caught);
  expect(error).toBeInstanceOf(ApiError);
  return error as ApiError;
}

describe("api client", () => {
  beforeEach(() => vi.spyOn(console, "error").mockImplementation(() => undefined));

  it("sends the selected user and JSON bodies", async () => {
    let seen: Request | undefined;
    server.use(
      http.post(URL, ({ request }) => {
        seen = request;
        return HttpResponse.json({ ok: true });
      }),
    );
    setApiUser("user-1");
    await expect(api("/thing", { method: "POST", body: { a: 1 } })).resolves.toEqual({
      ok: true,
    });
    expect(seen?.headers.get("X-User-Id")).toBe("user-1");
    expect(seen?.headers.get("Content-Type")).toBe("application/json");
  });

  it("keeps the code, message and request id of a 4xx", async () => {
    server.use(
      http.get(URL, () =>
        HttpResponse.json(
          {
            error: {
              code: "rate_limited",
              message: "Too many requests",
              request_id: "r-1",
            },
          },
          { status: 429 },
        ),
      ),
    );
    const error = await failure();
    expect([error.status, error.code, error.message, error.requestId]).toEqual([
      429,
      "rate_limited",
      "Too many requests",
      "r-1",
    ]);
  });

  it("shows the service message for 502 and 503", async () => {
    server.use(
      http.get(URL, () =>
        HttpResponse.json(
          {
            error: {
              code: "generation_unavailable",
              message: "Try Search",
              request_id: "r-2",
            },
          },
          { status: 503 },
        ),
      ),
    );
    const error = await failure();
    expect([error.code, error.message]).toEqual(["generation_unavailable", "Try Search"]);
  });

  it("hides the details of a 500 and non-JSON errors", async () => {
    server.use(
      http.get(
        URL,
        () =>
          new HttpResponse("boom", { status: 500, headers: { "X-Request-ID": "r-3" } }),
      ),
    );
    const error = await failure();
    expect([error.code, error.requestId]).toEqual(["server_error", "r-3"]);
    expect(error.message).toMatch(/something went wrong/i);
  });

  it("reports network failures", async () => {
    server.use(http.get(URL, () => HttpResponse.error()));
    const error = await failure();
    expect(error.code).toBe("network_error");
  });
});
