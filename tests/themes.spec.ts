import { test, expect } from "@playwright/test";

test("temas locais, símbolo e gráficos", async ({ page }) => {
  await page.goto("/");
  const theme = page.getByLabel("Tema", { exact: true });
  const brand = page.getByRole("img", { name: "INFRAWAY" });
  await expect(brand).toBeVisible();
  expect(
    await brand.evaluate((el) => (el as HTMLImageElement).naturalWidth),
  ).toBe(192);
  await expect(theme).toHaveValue("light");
  for (const name of ["night", "dracula", "light"]) {
    await theme.selectOption(name);
    await page.reload();
    await expect(theme).toHaveValue(name);
    await expect(page.locator("html")).toHaveAttribute("data-theme", name);
    await expect(page.locator("tbody tr")).toHaveCount(3);
    await expect(page.locator(".plot circle").first()).not.toHaveCSS(
      "stroke",
      "none",
    );
    await page.screenshot({ path: ".local/" + name + ".png", fullPage: true });
  }
  await page.setViewportSize({ width: 360, height: 780 });
  await theme.selectOption("dracula");
  await page.getByRole("button", { name: "Novo cenário" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  expect(
    await page
      .getByRole("dialog")
      .evaluate((el) => el.getBoundingClientRect().right),
  ).toBeLessThanOrEqual(360);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    360,
  );
  await page.screenshot({ path: ".local/narrow.png" });
});
