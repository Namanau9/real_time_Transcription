import { expect, test } from "@playwright/test";
test("microphone stream produces a partial, saves, reloads, edits and deletes", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Start recording" }).click();
  await expect(
    page.getByRole("button", { name: "Stop recording" }),
  ).toBeVisible({ timeout: 35000 });
  const start = Date.now();
  await expect(page.locator(".paper em")).toHaveText(/\S/, { timeout: 60000 });
  console.log("first visible provisional ms", Date.now() - start);
  const stop = Date.now();
  await page.getByRole("button", { name: "Stop recording" }).click();
  await expect(page.getByText("Saved to your library")).toBeVisible({
    timeout: 60000,
  });
  console.log("stop to saved ms", Date.now() - stop);
  await page.reload();
  await page
    .getByRole("button", { name: /Studio recording/ })
    .first()
    .click();
  await page.getByLabel("Title", { exact: true }).fill("Reviewed session");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Changes saved.")).toBeVisible();
  page.once("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: "Delete", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Library." })).toBeVisible();
});
