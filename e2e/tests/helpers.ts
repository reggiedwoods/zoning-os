import { expect, type Page } from "@playwright/test";

const ROLES: Record<string, string> = {
  "Alex Admin": "admin",
  "Dana Employee": "employee",
  "Luis Ortiz": "employee",
  "Mei Chen": "employee",
};

export async function signInAs(page: Page, name: string): Promise<void> {
  await page.goto("/ask");
  const switcher = page.getByRole("combobox", { name: /signed in as/i });
  await expect(switcher).toBeVisible();
  await switcher.selectOption({ label: `${name} (${ROLES[name] ?? "employee"})` });
  await expect(page.getByRole("heading", { name: "Ask the codes" })).toBeVisible();
}
