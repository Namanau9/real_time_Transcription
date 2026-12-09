import { expect, test } from "@playwright/test";

test("manual content stays literal, searchable and private to its browser", async ({
  page,
  browser,
}) => {
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Start recording" }),
  ).toBeEnabled();
  await page.getByRole("button", { name: "Library", exact: true }).click();
  await page.getByRole("button", { name: "New transcript" }).click();
  await page.getByLabel("Title", { exact: true }).fill("Reviewer's notes");
  const literal = "<strong>Meeting</strong> · आज";
  await page.getByLabel("Transcript", { exact: true }).fill(literal);
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Changes saved.")).toBeVisible();
  const url = await page
    .getByRole("link", { name: "Export TXT" })
    .getAttribute("href");
  expect(await (await page.request.get(url!)).text()).toBe(literal);

  const visitor = await browser.newContext({
    baseURL: "http://localhost:8080",
  });
  try {
    const bootstrap = await visitor.request.post("/api/v1/session", {
      headers: { origin: "http://localhost:8080" },
    });
    expect(bootstrap.ok()).toBeTruthy();
    expect((await visitor.request.get(url!)).status()).toBe(404);
  } finally {
    await visitor.close();
  }
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "Library" })
    .click();
  await page.getByLabel("Search transcripts").fill("Reviewer's");
  await expect(page.getByText(literal, { exact: true })).toBeVisible();
  await page.getByRole("button", { name: /Reviewer's notes/ }).click();
  page.once("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "Delete", exact: true }).click();
  await expect(page.getByText("No matching transcripts.")).toBeVisible();
});
