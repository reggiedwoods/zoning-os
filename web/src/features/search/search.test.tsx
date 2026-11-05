import { screen } from "@testing-library/react";
import { renderApp } from "../../test/render";

describe("Search", () => {
  it("lists passages linked to their pages, filtered by code", async () => {
    const { user } = renderApp("/search");
    await user.type(await screen.findByLabelText("Search terms"), "board of appeal");
    await user.click(await screen.findByRole("checkbox", { name: /Boston Zoning Code/ }));
    await user.click(screen.getByRole("button", { name: "Search" }));
    const links = await screen.findAllByRole("link", { name: /^Boston Zoning Code/ });
    expect(links.length).toBeGreaterThan(0);
    expect(screen.queryByRole("link", { name: /^IRC 2021/ })).not.toBeInTheDocument();
  });

  it("shows an empty state", async () => {
    const { user } = renderApp("/search");
    await user.type(await screen.findByLabelText("Search terms"), "zzzz qqqq");
    await user.click(screen.getByRole("button", { name: "Search" }));
    expect(await screen.findByText("No passages found.")).toBeInTheDocument();
  });
});
