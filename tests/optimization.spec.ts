import { test, expect } from "@playwright/test";

test("formula e otimiza recursos do check-in com restrições e visualização", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Estudos e modelos" }).click();
  await page
    .getByLabel("Disciplina ou análise")
    .selectOption("checkin_optimization");
  await page.getByLabel("Objetivo").selectOption("pareto");
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(
    page.getByText(/3\/3 alternativas avaliadas · 2 viáveis · 2 na fronteira/),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Formulação matemática e método" }),
  ).toBeVisible();
  await expect(
    page.locator('svg[aria-label="Fronteira de Pareto"]'),
  ).toBeVisible();
  await expect(
    page.getByText(/Base de passageiros #1 · Dados sintéticos/),
  ).toBeVisible();
  const sid = await page.getByLabel("Abrir estudo").inputValue();
  const response = await page.request.get(`/api/studies?pid=1&id=${sid}`);
  const entry = await response.json();
  expect(entry.result.optimization.frontier).toEqual([7, 8]);
  expect(entry.result.optimization.selected).toBeNull();
  await page.getByRole("button", { name: "Novo estudo" }).click();
  await page.getByLabel("Orçamento por turno").fill("1200");
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(
    page.getByText(/Nenhuma alternativa na faixa declarada/).first(),
  ).toBeVisible();
});
