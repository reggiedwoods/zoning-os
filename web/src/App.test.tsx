import { screen, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { server } from "./mocks/server";
import { admin, employee, renderApp } from "./test/render";

describe("App shell", () => {
  it("shows the simulated-login banner and the selected user", async () => {
    renderApp("/ask");
    expect(await screen.findByText(/login is simulated/i)).toBeInTheDocument();
    expect(screen.getByRole("combobox", { name: /signed in as/i })).toHaveValue(
      employee().id,
    );
  });

  it("hides the Ingestion link from employees and shows it to admins", async () => {
    const { user } = renderApp("/ask");
    const nav = await screen.findByRole("navigation", { name: "Main" });
    expect(
      within(nav).queryByRole("link", { name: "Ingestion" }),
    ).not.toBeInTheDocument();
    await user.selectOptions(
      screen.getByRole("combobox", { name: /signed in as/i }),
      admin().id,
    );
    expect(await screen.findByRole("link", { name: "Ingestion" })).toBeInTheDocument();
    expect(localStorage.getItem("zoning-os.userId")).toBe(admin().id);
  });

  it("does not route employees to the admin screen", async () => {
    renderApp("/admin/ingestion");
    expect(await screen.findByText("Page not found.")).toBeInTheDocument();
  });

  it("redirects the root to Ask", async () => {
    renderApp("/");
    expect(
      await screen.findByRole("heading", { name: "Ask the codes" }),
    ).toBeInTheDocument();
  });

  it("shows an error when users can't load", async () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    server.use(http.get("*/api/v1/users", () => new HttpResponse(null, { status: 500 })));
    renderApp("/ask");
    expect(await screen.findByRole("alert")).toHaveTextContent(/something went wrong/i);
  });

  it("explains when no users are seeded", async () => {
    server.use(http.get("*/api/v1/users", () => HttpResponse.json({ items: [] })));
    renderApp("/ask");
    expect(await screen.findByRole("alert")).toHaveTextContent(/make seed/i);
  });
});
