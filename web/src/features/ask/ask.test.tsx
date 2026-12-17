import { screen, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { server } from "../../mocks/server";
import { renderApp } from "../../test/render";

const CEILING = "What is the minimum ceiling height for habitable rooms?";

describe("Ask", () => {
  it("answers with citations and opens the cited passage with the quote highlighted", async () => {
    const { user } = renderApp("/ask");
    await user.type(await screen.findByLabelText("Question"), CEILING);
    await user.click(await screen.findByRole("checkbox", { name: /IRC 2021/ }));
    await user.click(screen.getByRole("button", { name: "Ask" }));

    const answer = await screen.findByRole("region", { name: "Answer" });
    expect(within(answer).getByText(/Not legal advice/)).toBeInTheDocument();
    const marker = within(answer).getByRole("button", { name: /^Citation 1: IRC 2021/ });
    await user.click(marker);

    const panel = await screen.findByRole("dialog", { name: "Cited passage" });
    expect(await within(panel).findByRole("heading", { level: 2 })).toHaveTextContent(
      "IRC 2021",
    );
    expect(panel.querySelector("mark")).not.toBeNull();
    expect(within(panel).getByRole("link", { name: "Open full page" })).toHaveAttribute(
      "href",
      expect.stringMatching(/^\/documents\/.+\/pages\/\d+$/),
    );
    await user.click(within(panel).getByRole("button", { name: "Close" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("opens a citation from the citation list too", async () => {
    const { user } = renderApp("/ask");
    await user.type(await screen.findByLabelText("Question"), CEILING);
    await user.click(screen.getByRole("button", { name: "Ask" }));
    const list = await screen.findByRole("heading", { name: "Citations" });
    const first = within(list.nextElementSibling as HTMLElement).getAllByRole(
      "button",
    )[0]!;
    await user.click(first);
    expect(
      await screen.findByRole("dialog", { name: "Cited passage" }),
    ).toBeInTheDocument();
  });

  it("says when the codes don't address the question", async () => {
    const { user } = renderApp("/ask");
    await user.type(await screen.findByLabelText("Question"), "zzz qqq xxx");
    await user.click(screen.getByRole("button", { name: "Ask" }));
    expect(
      await screen.findByRole("heading", {
        name: "The selected codes don't address this",
      }),
    ).toBeInTheDocument();
    expect(screen.getByText("No passages found.")).toBeInTheDocument();
  });

  it("offers Search when an answer is unavailable", async () => {
    server.use(
      http.post("*/api/v1/answers", () =>
        HttpResponse.json({
          question_id: "q",
          answer_status: "unavailable",
          answer_text: null,
          citations: [],
          passages: [],
          notice: null,
        }),
      ),
    );
    const { user } = renderApp("/ask");
    await user.type(await screen.findByLabelText("Question"), CEILING);
    await user.click(screen.getByRole("button", { name: "Ask" }));
    expect(await screen.findByRole("link", { name: "Try Search" })).toHaveAttribute(
      "href",
      "/search",
    );
  });

  it("shows the error message and request id", async () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    server.use(
      http.post("*/api/v1/answers", () =>
        HttpResponse.json(
          {
            error: {
              code: "generation_unavailable",
              message: "Try Search instead.",
              request_id: "req-42",
            },
          },
          { status: 503 },
        ),
      ),
    );
    const { user } = renderApp("/ask");
    await user.type(await screen.findByLabelText("Question"), CEILING);
    await user.click(screen.getByRole("button", { name: "Ask" }));
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Try Search instead.");
    expect(alert).toHaveTextContent("Request ID: req-42");
  });

  it("keeps Ask disabled until the question has three characters", async () => {
    const { user } = renderApp("/ask");
    const button = await screen.findByRole("button", { name: "Ask" });
    await user.type(screen.getByLabelText("Question"), "ab");
    expect(button).toBeDisabled();
    await user.type(screen.getByLabelText("Question"), "c");
    expect(button).toBeEnabled();
  });
});
