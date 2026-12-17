import { screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { fixtures } from "../../mocks/handlers";
import { server } from "../../mocks/server";
import { renderApp } from "../../test/render";

describe("Library", () => {
  it("lists corpora with their counts and opens a corpus", async () => {
    const { user } = renderApp("/library");
    await user.click(await screen.findByRole("link", { name: "Boston Zoning Code" }));
    const boston = fixtures.documents.find((doc) => doc.corpus === "boston-zoning")!;
    expect(await screen.findByRole("link", { name: boston.title })).toBeInTheDocument();
    expect(screen.getByText(/sha256/)).toHaveTextContent(boston.sha256);
  });

  it("explains a corpus that isn't loaded", async () => {
    server.use(
      http.get("*/api/v1/corpora", () =>
        HttpResponse.json({
          items: [
            {
              ...fixtures.corpora[0]!,
              status: "empty",
              document_count: 0,
              passage_count: 0,
            },
          ],
        }),
      ),
    );
    renderApp("/library");
    expect(await screen.findByText(/Not loaded yet/)).toBeInTheDocument();
  });

  it("shows an empty corpus", async () => {
    server.use(
      http.get("*/api/v1/documents", () =>
        HttpResponse.json({ items: [], page: 1, total: 0 }),
      ),
    );
    renderApp("/library/irc-2021");
    expect(
      await screen.findByText("No documents in this corpus yet."),
    ).toBeInTheDocument();
  });

  it("shows a page's extracted text with its Municode link and paging", async () => {
    const page = fixtures.pages.find((item) => item.source_url)!;
    renderApp(`/documents/${page.document_id}/pages/${page.page_number}`);
    expect(
      await screen.findByRole("heading", {
        name: `Page ${page.page_number} of ${page.page_count}`,
      }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "View on Municode" })).toHaveAttribute(
      "rel",
      "noopener noreferrer",
    );
    expect(screen.getByRole("link", { name: "Next page" })).toBeInTheDocument();
  });

  it("reports a missing page", async () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    renderApp("/documents/unknown/pages/1");
    expect(await screen.findByRole("alert")).toHaveTextContent("Page not found");
  });
});
