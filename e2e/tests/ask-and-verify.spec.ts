import { expect, test } from "@playwright/test";
import { signInAs } from "./helpers";

test("UF-1: ask, open the citation and verify the page", async ({ page }) => {
  await signInAs(page, "Dana Employee");
  await page
    .getByLabel("Question")
    .fill("What is the minimum ceiling height for habitable rooms in a dwelling?");
  await page.getByRole("checkbox", { name: /IRC 2021/ }).check();
  await page.getByRole("button", { name: "Ask" }).click();

  const answer = page.getByRole("region", { name: "Answer" });
  await expect(answer.getByText(/Not legal advice/)).toBeVisible();
  await answer.getByRole("button", { name: /^Citation 1: IRC 2021 §R305/ }).click();

  const panel = page.getByRole("dialog", { name: "Cited passage" });
  await expect(panel.getByRole("heading", { level: 2 })).toContainText("§R305");
  await expect(panel.locator("mark")).toContainText(/\S/);
  await panel.getByRole("link", { name: "Open full page" }).click();
  await expect(page.getByRole("heading", { name: /^Page \d+ of \d+$/ })).toBeVisible();
  await expect(page.getByText(/Minimum height/)).toBeVisible();
  await page.goBack();
  await expect(page.getByRole("heading", { name: "Ask the codes" })).toBeVisible();
});
