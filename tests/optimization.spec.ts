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

test("vincula alternativas de engenharia a fluxo de caixa e análise de risco", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Estudos e modelos" }).click();
  await page
    .getByLabel("Disciplina ou análise")
    .selectOption("checkin_optimization");
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(
    page.getByRole("heading", { name: "Formulação matemática e método" }),
  ).toBeVisible();
  const source = Number(await page.getByLabel("Abrir estudo").inputValue());
  await page.getByRole("button", { name: "Novo estudo" }).click();
  await page.getByLabel("Disciplina ou análise").selectOption("economics");
  await page
    .getByLabel("Estudo de otimização vinculado")
    .selectOption(String(source));
  await expect(
    page.getByLabel("Fluxo de caixa e premissas econômicas"),
  ).toBeVisible();
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(
    page.getByRole("heading", { name: "Fluxo de caixa e projeções anuais" }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Risco econômico — Monte Carlo" }),
  ).toBeVisible();
  const response = await page.request.get(
    `/api/studies?pid=1&id=${await page.getByLabel("Abrir estudo").inputValue()}`,
  );
  const entry = await response.json();
  expect(entry.params.optimization.id).toBe(source);
  expect(entry.params.classification).toBe("ficticio");
  expect(entry.result.economics.alternatives).toHaveLength(2);
  expect(entry.result.economics.risk).toHaveLength(2);
});

test("executa lote DOE vinculado ao problema e preserva as restrições", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Estudos e modelos" }).click();
  await page
    .getByLabel("Disciplina ou análise")
    .selectOption("checkin_optimization");
  await page.getByLabel("Limite P95 (s)").fill("450");
  await page.getByLabel("Orçamento por turno").fill("1500");
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(
    page.getByRole("heading", { name: "Formulação matemática e método" }),
  ).toBeVisible();
  const sid = await page.getByLabel("Abrir estudo").inputValue();
  await page.getByRole("button", { name: "Experimentos" }).click();
  await page.getByLabel("Otimização de origem").selectOption(sid);
  await expect(page.getByLabel("Mínimo de balcões")).toHaveValue("6");
  await page.getByLabel("Método").selectOption("doe");
  await page.getByLabel("Demanda e serviço (± %)").fill("0");
  await page.getByLabel("Preços e CAPEX (± %)").fill("0");
  await page.getByRole("button", { name: "Conferir tamanho do lote" }).click();
  await expect(page.getByText(/3 avaliações planejadas/)).toBeVisible();
  await page.getByRole("button", { name: "Iniciar lote" }).click();
  await expect(page.getByText("Concluído · 3/3")).toBeVisible({
    timeout: 10000,
  });
  await expect(
    page.getByText(new RegExp(`Otimização de origem #${sid} · P95 ≤ 450 s`)),
  ).toBeVisible();
});

test("valida base por regras e vincula o resultado à formulação", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Estudos e modelos" }).click();
  await page.getByLabel("Disciplina ou análise").selectOption("rules");
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(page.getByText(/3 regras sobre 659 registros/)).toBeVisible();
  const sid = await page.getByLabel("Abrir estudo").inputValue();
  await page.getByRole("button", { name: "Novo estudo" }).click();
  await page
    .getByLabel("Disciplina ou análise")
    .selectOption("checkin_optimization");
  await page.getByLabel("Validação de origem").selectOption(sid);
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(
    page.getByText(
      new RegExp(`Validação vinculada #${sid} · 0 regras divergentes`),
    ),
  ).toBeVisible();
});

test("consulta evidências aceitas e se abstém diante de informação ausente", async ({
  page,
}) => {
  await page.goto("/");
  const doc = await page.request.post("/api/study", {
    data: {
      pid: 1,
      kind: "document",
      title: "Fonte fictícia do assistente",
      source: "Sintético",
      filename: "fonte-assistente.txt",
      file: Buffer.from(
        "O indicador requisitoficticiounico deve ser inferior a 10 min.",
      ).toString("base64"),
    },
  });
  expect(doc.ok()).toBeTruthy();
  const { id } = await doc.json();
  const review = await page.request.post("/api/finding", {
    data: {
      pid: 1,
      sid: id,
      item: 1,
      author: "Analista",
      reason: "Exemplo fictício",
      decision: "Aceitar evidência",
    },
  });
  expect(review.ok()).toBeTruthy();
  await page.getByRole("button", { name: "Estudos e modelos" }).click();
  await page.getByLabel("Disciplina ou análise").selectOption("assistant");
  await page
    .getByLabel("Pergunta técnica")
    .fill("Qual o requisitoficticiounico?");
  await page.getByLabel("Somente evidências aceitas").check();
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(
    page.getByText(/Foram recuperados 1 trechos com evidência aceita/),
  ).toBeVisible();
  await page.getByText("Abrir fontes citadas").click();
  await expect(
    page.getByRole("button", { name: /fonte-assistente.txt/ }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Novo estudo" }).click();
  await page.getByLabel("Pergunta técnica").fill("termoausente984512");
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(
    page.getByText(/Não foi possível concluir documentalmente/),
  ).toBeVisible();
});
