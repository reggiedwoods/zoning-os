import { render } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { App } from "../App";
import { AppProviders, makeQueryClient } from "../AppProviders";
import { fixtures } from "../mocks/handlers";

export const admin = () => fixtures.users.find((user) => user.role === "admin")!;
export const employee = () => fixtures.users.find((user) => user.role === "employee")!;

export function renderApp(route = "/ask", userId = employee().id) {
  localStorage.setItem("zoning-os.userId", userId);
  const client = makeQueryClient();
  client.setDefaultOptions({
    queries: { retry: false, staleTime: 0 },
    mutations: { retry: false },
  });
  const user = userEvent.setup();
  const view = render(
    <AppProviders client={client}>
      <MemoryRouter initialEntries={[route]}>
        <App />
      </MemoryRouter>
    </AppProviders>,
  );
  return { user, ...view };
}
