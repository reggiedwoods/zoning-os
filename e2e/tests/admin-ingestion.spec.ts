import { expect, test } from "@playwright/test";
import { signInAs } from "./helpers";

test("UF-4: admins see ingestion runs; employees can't reach them", async ({ page, request }) => {
  await signInAs(page, "Alex Admin");
  await page.getByRole("link", { name: "Ingestion" }).click();
  const rows = page.getByRole("table").getByRole("row");
  await expect(rows).toHaveCount(5);
  await expect(page.getByRole("cell", { name: "succeeded" }).first()).toBeVisible();

  await signInAs(page, "Dana Employee");
  await expect(page.getByRole("link", { name: "Ingestion" })).toHaveCount(0);

  const users = (await (await request.get("/api/v1/users")).json()) as {
    items: { id: string; role: string }[];
  };
  const employee = users.items.find((user) => user.role === "employee");
  const response = await request.get("/api/v1/admin/ingestion-runs", {
    headers: { "X-User-Id": employee?.id ?? "" },
  });
  expect(response.status()).toBe(403);
});
