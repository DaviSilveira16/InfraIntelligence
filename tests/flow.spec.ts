import { test, expect } from "@playwright/test";
test("projeto, validação, grade, exportação e isolamento", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const button = (name: RegExp) =>
    page.getByRole("button", { name }).first().click();
  await page.goto("/");
  await expect(page.locator("tbody tr")).toHaveCount(3);
  await page.getByLabel("Indicador do gráfico").selectOption("mean");
  await page.getByLabel("Filtrar cenários").selectOption("Inviáveis");
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await button(/Projeto atual/);
  await button(/Novo projeto/);
  for (const [key, value] of [
    ["name", "Ensaios"],
    ["client", "Laboratório"],
    ["author", "Ana"],
  ])
    await page.locator("input[name=" + key + "]").fill(value);
  await button(/Criar projeto/);
  await button(/Importar dados/);
  const file = page.locator("input[type=file]");
  await file.setInputFiles({
    name: "a.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("id,chegada_s,atendimento_s\nA,0,0"),
  });
  await page.getByLabel(/Origem e versão/).fill("Teste v1");
  await page.getByLabel(/Licença/).fill("Autorizado");
  await button(/Validar e importar/);
  await expect(page.locator(".error")).toContainText("Registro 1");
  await file.setInputFiles("examples/terminal.csv");
  await button(/Validar e importar/);
  await button(/Novo cenário/);
  await page.getByLabel("Modo").selectOption("grid");
  await page.getByLabel("Mínimo de balcões").fill("6");
  await page.getByLabel("Máximo de balcões").fill("8");
  await button(/Calcular/);
  await expect(page.locator("tbody tr")).toHaveCount(3);
  await expect(page.locator(".cards")).toContainText("1.412,54");
  await page.locator("tbody").getByText("7 balcões").click();
  await button(/Verificar por testes/);
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await page.locator("tbody").getByText("7 balcões").click();
  await expect(page.getByRole("dialog")).toContainText("Verificado por testes");
  await button(/Fechar/);
  await button(/Exportar relatório/);
  const download = page.waitForEvent("download");
  await page.getByText("Relatório HTML").click();
  expect((await download).suggestedFilename()).toBe("estudo-2-2.html");
  await button(/Fechar/);
  await button(/Projeto atual/);
  await button(/Terminal Norte/);
  await expect(page.locator("tbody")).toContainText("Intermediário");
  expect(errors).toEqual([]);
});
test("tela estreita", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.locator("tbody tr")).toHaveCount(3);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    390,
  );
  await page.screenshot({ path: ".local/mobile.png", fullPage: true });
  await page.getByLabel("Menu").click();
  await page.getByRole("button", { name: "Histórico" }).click();
  await expect(page.getByText("Eventos do projeto")).toBeVisible();
});
test("sugestão de colunas com conversão explícita", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: /Projeto atual/ }).click();
  await page.getByRole("button", { name: "Novo projeto" }).click();
  for (const [key, value] of Object.entries({
    name: "Colunas",
    client: "Ensaio",
    author: "Ana",
  }))
    await page.locator("input[name=" + key + "]").fill(value);
  await page.getByRole("button", { name: "Criar projeto" }).click();
  await page.getByRole("button", { name: "Importar dados" }).first().click();
  await page.locator("input[type=file]").setInputFiles({
    name: "alias.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("Duração_min,Passageiro,Chegada_min\n2,P1,3\n1,P2,4"),
  });
  await page.getByText("Colunas e unidades de entrada").click();
  await page.getByRole("button", { name: "Sugerir mapeamento" }).click();
  await expect(page.locator("input[name=duration]")).toHaveValue("Duração_min");
  await expect(page.locator("select[name=unit]")).toHaveValue("min");
  await page.getByLabel(/Origem e versão/).fill("Sintético");
  await page.getByLabel(/Licença/).fill("Autorizado");
  await page.getByRole("button", { name: "Validar e importar" }).click();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  const home = await (await page.request.get("/api/state")).json();
  const pid = home.projects.find(
    (p: { name: string }) => p.name === "Colunas",
  ).id;
  const state = await (await page.request.get("/api/state?pid=" + pid)).json();
  const output = await (
    await page.request.get("/api/data?pid=" + pid + "&did=" + state.dataset.id)
  ).json();
  expect(output).toEqual([
    ["P1", 180, 120],
    ["P2", 240, 60],
  ]);
});
test("importa chegadas com data, segundos e fuso de origem", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: /Projeto atual/ }).click();
  await page.getByRole("button", { name: "Novo projeto" }).click();
  for (const [key, value] of Object.entries({
    name: "Horários ISO",
    client: "Ensaio",
    author: "Ana",
  })) {
    await page.locator("input[name=" + key + "]").fill(value);
  }
  await page.getByRole("button", { name: "Criar projeto" }).click();
  await page.getByRole("button", { name: "Importar dados" }).first().click();
  await page
    .locator("input[type=file]")
    .setInputFiles({
      name: "tempos.csv",
      mimeType: "text/csv",
      buffer: Buffer.from(
        "id,chegada_s,atendimento_s\nA,2026-12-17T06:45:00-03:00,120\nB,2026-12-17T09:46:00Z,180",
      ),
    });
  await page.getByLabel("Usar mapeamento personalizado").check();
  await page.getByText("Colunas e unidades de entrada").click();
  await page.getByLabel("Formato das chegadas").selectOption("iso8601");
  await page
    .getByLabel("Início da janela com fuso")
    .fill("2026-12-17T06:00:00-03:00");
  await page.getByLabel(/Origem e versão/).fill("Observação sintética");
  await page.getByLabel(/Licença/).fill("Autorizado");
  await page.getByRole("button", { name: "Validar e importar" }).click();
  await page.getByRole("button", { name: "Dados de entrada" }).click();
  await expect(page.getByText(/UTC 2026-12-17T09:00:00\+00:00/)).toBeVisible();
  const href = await page
    .getByRole("link", { name: "Dados processados" })
    .getAttribute("href");
  expect(await (await page.request.get(href!)).json()).toEqual([
    ["A", 2700, 120],
    ["B", 2760, 180],
  ]);
});

test("proteção de origem", async ({ request }) => {
  const response = await request.post("/api/project", {
    headers: { Origin: "https://example.org" },
    data: { name: "A", author: "B", client: "C" },
  });
  expect(response.status()).toBe(403);
});
