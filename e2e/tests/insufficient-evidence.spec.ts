import { expect, test } from "@playwright/test";
import { signInAs } from "./helpers";

test("UF-2: an off-topic question gets no generated answer", async ({ page }) => {
  await signInAs(page, "Luis Ortiz");
  await page.getByLabel("Question").fill("What is the capital of France?");
  await page.getByRole("button", { name: "Ask" }).click();
  await expect(
    page.getByRole("heading", { name: "The selected codes don't address this" }),
  ).toBeVisible();
  await expect(page.getByRole("heading", { name: "Citations" })).toHaveCount(0);
});
