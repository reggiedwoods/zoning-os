import { screen, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { server } from "../../mocks/server";
import { admin, renderApp } from "../../test/render";

describe("Ingestion", () => {
  it("shows one run per document to admins", async () => {
    renderApp("/admin/ingestion", admin().id);
    const table = await screen.findByRole("table");
    expect(within(table).getAllByRole("row")).toHaveLength(5);
    expect(within(table).getAllByText("succeeded").length).toBeGreaterThan(0);
  });

  it("shows when nothing is ingested", async () => {
    server.use(
      http.get("*/api/v1/admin/ingestion-runs", () => HttpResponse.json({ items: [] })),
    );
    renderApp("/admin/ingestion", admin().id);
    expect(await screen.findByText(/Nothing has been ingested/)).toBeInTheDocument();
  });
});
