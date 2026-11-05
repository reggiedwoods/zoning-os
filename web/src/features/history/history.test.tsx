import { screen } from "@testing-library/react";
import { renderApp } from "../../test/render";

describe("History", () => {
  it("starts empty", async () => {
    renderApp("/history");
    expect(await screen.findByText(/haven't asked anything yet/)).toBeInTheDocument();
  });

  it("lists asked questions and opens one", async () => {
    const { user } = renderApp("/ask");
    await user.type(await screen.findByLabelText("Question"), "minimum ceiling height");
    await user.click(screen.getByRole("button", { name: "Ask" }));
    await screen.findByRole("region", { name: "Answer" });
    await user.click(screen.getByRole("link", { name: "History" }));
    await user.click(await screen.findByRole("link", { name: "minimum ceiling height" }));
    expect(
      await screen.findByRole("heading", { name: "minimum ceiling height" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Citations" })).toBeInTheDocument();
  });
});
