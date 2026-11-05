import { expect, test } from "@playwright/test";
import { signInAs } from "./helpers";

test("UF-3: browse Boston zoning, then land on an IBC page from Search", async ({ page }) => {
  await signInAs(page, "Mei Chen");
  await page.getByRole("link", { name: "Library" }).click();
  await page.getByRole("link", { name: "Boston Zoning Code" }).click();
  await page.getByRole("heading", { level: 1 }).getByRole("link").first().click();
  await expect(page.getByRole("heading", { name: /^Page 1 of \d+$/ })).toBeVisible();
  await expect(page.getByRole("link", { name: "View on Municode" })).toHaveAttribute(
    "href",
    /library\.municode\.com/,
  );
  await page.getByRole("link", { name: "Next page" }).click();
  await expect(page.getByRole("heading", { name: /^Page 2 of \d+$/ })).toBeVisible();

  await page.getByRole("link", { name: "Search" }).click();
  await page.getByLabel("Search terms").fill("occupant load");
  await page.getByRole("checkbox", { name: /IBC 2021/ }).check();
  await page.getByRole("button", { name: "Search" }).click();
  await page.getByRole("link", { name: /^IBC 2021/ }).first().click();
  await expect(page.getByRole("heading", { name: /^Page \d+ of \d+$/ })).toBeVisible();
});
