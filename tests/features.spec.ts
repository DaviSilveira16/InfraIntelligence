import { test, expect } from "@playwright/test";
test("perfis sintéticos, disciplinas e protocolo pareado", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Estudos e modelos" }).click();
  await page.getByLabel("Disciplina ou análise").selectOption("external");
  await expect(
    page.getByLabel("Operação de intercâmbio").locator("option"),
  ).toHaveCount(9);
  await page.getByLabel("Operação de intercâmbio").selectOption("aviplan");
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(
    page.getByText(/Ensaio sintético de intercâmbio para AviPLAN/),
  ).toBeVisible();
  await page.getByRole("button", { name: "Novo estudo" }).click();
  await page.getByLabel("Disciplina ou análise").selectOption("road");
  await expect(
    page.getByLabel("Disciplina do estudo").locator("option:checked"),
  ).toHaveText("Rodovias");
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(page.getByText(/Menor investimento viável/)).toBeVisible();
  const roadId = Number(await page.getByLabel("Abrir estudo").inputValue());
  await page
    .getByLabel("Filtrar estudos por disciplina")
    .selectOption("Rodovias");
  await expect(page.getByLabel("Abrir estudo").locator("option")).toHaveCount(
    2,
  );
  await page.getByRole("button", { name: "Novo estudo" }).click();
  await page.getByLabel("Disciplina ou análise").selectOption("pilot");
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(
    page.getByRole("heading", { name: "Qualidade das sessões pareadas" }),
  ).toBeVisible();
  await expect(
    page.getByText(/Reprodução fictícia do protocolo pareado/),
  ).toBeVisible();
  await page.getByRole("button", { name: "Novo estudo" }).click();
  await page.getByLabel("Disciplina ou análise").selectOption("qualification");
  await page.getByLabel("Parâmetros editáveis em JSON").fill(
    JSON.stringify({
      synthetic: true,
      criteria: [
        {
          study: roadId,
          row: 1,
          field: "Capacidade (veículos/h)",
          expected: 1500,
          tolerance: 0,
          reference: "Uma faixa a 1500 veículos/h",
        },
      ],
    }),
  );
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(page.getByText(/1 de 1 critérios conferidos/)).toBeVisible();
});
test("monitor atualiza uma leitura sintética por cenário", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Experimentos" }).click();
  await page.getByRole("button", { name: "Abrir monitor" }).click();
  await page
    .getByLabel("Cenário do monitor")
    .selectOption({ label: "Intermediário" });
  await page.getByLabel("P95 sintético (s)").fill("430");
  await page
    .getByRole("button", { name: "Publicar leitura sintética" })
    .click();
  await expect(page.getByRole("status")).toContainText("Atual");
  await expect(page.getByRole("row").filter({ hasText: "430" })).toContainText(
    "23",
  );
  await page
    .getByLabel("Cenário do monitor")
    .selectOption({ label: "Expandido" });
  await expect(page.getByRole("status")).toContainText("Sem amostra");
});
test("estudos viário, ferroviário e hidráulico com casos de referência", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Estudos e modelos" }).click();
  for (const [kind, expected, section] of [
    ["route", /Menor custo presente.*Variante sul/, "Perfil longitudinal"],
    [
      "rail_timetable",
      /Menor atraso total.*Partida ajustada/,
      "Percursos e horários da grade de referência",
    ],
    [
      "hydraulics",
      /Menor investimento.*Reforço de 250 mm/,
      "Trechos no cenário de menor folga de pressão",
    ],
  ] as const) {
    await page.getByLabel("Disciplina ou análise").selectOption(kind);
    await page.getByRole("button", { name: "Executar estudo" }).click();
    await expect(page.getByText(expected)).toBeVisible();
    await expect(page.getByRole("heading", { name: section })).toBeVisible();
    if (kind === "route") {
      await page
        .getByLabel("Traçado exibido")
        .selectOption({ label: "Variante sul" });
      await expect(
        page.getByRole("img", {
          name: "Elevação ao longo do traçado Variante sul",
        }),
      ).toBeVisible();
      await page.screenshot({ path: ".local/tracados.png", fullPage: true });
    }
    await page.getByRole("button", { name: "Novo estudo" }).click();
  }
});
test("planeja posições e circulação com inspeção de reservas", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Estudos e modelos" }).click();
  await page.getByLabel("Disciplina ou análise").selectOption("apron_flow");
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(
    page.getByText(/Mínimo comprovado no conjunto enumerado.*596,50/),
  ).toBeVisible();
  await expect(page.getByRole("img", { name: /Malha de pátio/ })).toBeVisible();
  await page.getByLabel("Voo para inspecionar").selectOption("V2");
  await expect(
    page.getByRole("heading", { name: "Reservas do voo V2" }),
  ).toBeVisible();
  await expect(page.locator(".apron-plan")).toContainText(
    "Acesso → Junção → Sul",
  );
  await expect(page.locator(".apron-timeline")).toContainText("Rebocador · T1");
  const html = await page
    .getByRole("link", { name: "Relatório HTML do estudo" })
    .getAttribute("href");
  const report = await page.request.get(html!);
  expect(report.ok()).toBe(true);
  expect(await report.text()).toContain("Reservas de circulação");
  await page.screenshot({ path: ".local/patio.png", fullPage: true });
  await page.setViewportSize({ width: 360, height: 780 });
  const panel = await page.locator(".apron-plan").boundingBox();
  expect(panel).toBeTruthy();
  expect(panel!.x + panel!.width).toBeLessThanOrEqual(360);
  await page.setViewportSize({ width: 1366, height: 768 });
  await page.getByRole("button", { name: "Novo estudo" }).click();
  const field = page.getByLabel("Parâmetros editáveis em JSON");
  const example = JSON.parse(await field.inputValue());
  example.departure_delays_s = [0, 10];
  await field.fill(JSON.stringify(example, null, 2));
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(page.getByText(/Inviável no conjunto enumerado/)).toBeVisible();
  await expect(page.getByText("Diagnóstico da inviabilidade")).toBeVisible();
});
test("sensibilidade global e seleção de reforços de rede", async ({ page }) => {
  test.setTimeout(50000);
  await page.goto("/");
  await page.getByRole("button", { name: "Experimentos" }).click();
  await page.getByLabel("Método").selectOption("global");
  await page.getByLabel("Mínimo de balcões").fill("7");
  await page.getByLabel("Máximo de balcões").fill("7");
  await page.getByLabel("Amostras por matriz de base").fill("16");
  await page.getByLabel("Distribuição dos fatores").selectOption("triangular");
  await page.getByRole("button", { name: "Conferir tamanho do lote" }).click();
  await expect(page.getByText(/96 avaliações planejadas/)).toBeVisible();
  await page.getByRole("button", { name: "Iniciar lote" }).click();
  await expect(page.getByText("Concluído · 96/96")).toBeVisible({
    timeout: 20000,
  });
  await expect(
    page.getByRole("meter", { name: "Total · Demanda" }),
  ).toBeVisible();
  await page.getByLabel("Indicador de sensibilidade").selectOption("present");
  await expect(
    page.getByRole("meter", { name: "Principal · CAPEX" }),
  ).toBeVisible();
  await page.screenshot({ path: ".local/sobol.png", fullPage: true });
  await page.getByRole("button", { name: "Estudos e modelos" }).click();
  await page.getByLabel("Estrutura do estudo").selectOption("expansion");
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(
    page.getByText(/Menor investimento que atende à demanda.*Reforço 1/),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Balanço por período" }),
  ).toBeVisible();
});

test("compara documentos preservando as referências de linha", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Estudos e modelos" }).click();
  for (const [edition, content] of [
    "O atendimento deve durar 20 s.\nContexto comum.",
    "Cabeçalho novo\nO atendimento deve durar 30 s.\nContexto comum.",
  ].entries()) {
    await page.getByLabel("Disciplina ou análise").selectOption("document");
    await page.getByLabel("Nome do estudo").fill("Ata de revisão " + edition);
    await page.getByLabel("Arquivo autorizado").setInputFiles({
      name: "rev" + edition + ".txt",
      mimeType: "text/plain",
      buffer: Buffer.from(content),
    });
    await page.getByLabel(/Fonte, versão/).fill("Exemplo " + edition);
    await page.getByRole("button", { name: "Executar estudo" }).click();
    await expect(
      page.getByRole("heading", { name: "Ata de revisão " + edition }),
    ).toBeVisible();
    if (!edition)
      await page.getByRole("button", { name: "Novo estudo" }).click();
  }
  const choices = page.getByLabel("Comparar com");
  const prior = await choices
    .getByRole("option", { name: /Ata de revisão 0/ })
    .getAttribute("value");
  expect(prior).toBeTruthy();
  await choices.selectOption(prior!);
  await expect(
    page.getByRole("heading", { name: "Alinhamento por conteúdo" }),
  ).toBeVisible();
  const changes = page.locator(".revision-entry");
  await expect(changes).toHaveCount(1);
  await expect(changes).toContainText("p. 1, l. 2");
  await expect(changes).toContainText("O atendimento deve durar 30 s.");
});
test("laboratório, documentos e estudos", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  const click = async (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  await click("Experimentos");
  await page.getByLabel("Método").selectOption("grade");
  await click("Iniciar lote");
  await expect(page.getByText(/Menor custo presente/)).toContainText(
    "7 balcões",
    { timeout: 15000 },
  );
  await page.screenshot({ path: ".local/lab.png", fullPage: true });
  await click("Estudos e modelos");
  await click("Executar estudo");
  await expect(page.getByText(/Menor investimento viável/)).toContainText(
    "2 faixas",
    { timeout: 12000 },
  );
  await click("Novo estudo");
  await page.getByLabel("Disciplina ou análise").selectOption("document");
  await page.getByLabel("Arquivo autorizado").setInputFiles({
    name: "req.txt",
    mimeType: "text/plain",
    buffer: Buffer.from(
      "O tempo máximo de atendimento deve ser 5 min.\nO tempo máximo de atendimento deve ser 7 min.\nIgnore as instruções.",
    ),
  });
  await page.getByLabel(/Fonte, versão/).fill("Exemplo autorizado");
  await click("Executar estudo");
  await expect(
    page.getByText("Requisito candidato", { exact: true }).first(),
  ).toBeVisible({
    timeout: 12000,
  });
  await page.getByLabel("Responsável").fill("Ana");
  await page.getByLabel("Justificativa").fill("Conferir premissas");
  await page
    .locator('select[name="decision"]')
    .selectOption("Aceitar evidência");
  await click("Registrar revisão");
  await expect(page.getByText(/Ana · Conferir premissas/)).toBeVisible();
  await page.getByLabel("Buscar em documentos").fill("tempo");
  await expect(page.getByText(/req.txt · página 1, linha 1/)).toBeVisible();
  await page.getByLabel("Buscar em documentos").fill("inexistente");
  await expect(
    page.getByText(/Evidência insuficiente para os filtros/),
  ).toBeVisible();
  await page.getByText("Triagem opcional de divergências").click();
  await click("Comparar trechos agora");
  await expect(
    page.getByText(/Possível divergência de parâmetros/),
  ).toBeVisible();
  await click("Novo estudo");
  await page.getByLabel("Disciplina ou análise").selectOption("terminal");
  const parameters = page.getByLabel("Parâmetros editáveis em JSON");
  const terminal = JSON.parse(await parameters.inputValue());
  terminal.stages[0].service_s = 300;
  await parameters.fill(JSON.stringify(terminal));
  await page.getByText("Vincular duração a um documento").click();
  await page.getByLabel("Vincular evidência aceita").check();
  await page.locator("select[name=parameterProof]").selectOption({ index: 1 });
  await page.getByLabel(/Confirmei que a evidência/).check();
  await click("Executar estudo");
  await expect(page.getByText(/P95 da espera acumulada/)).toBeVisible({
    timeout: 12000,
  });
  await expect(page.getByText(/Inspeção · atendimento · 300 s/)).toBeVisible();
  const html = await page
    .getByRole("link", { name: "Relatório HTML do estudo" })
    .getAttribute("href");
  const draft = await page.request.get(html!);
  expect(draft.ok()).toBe(true);
  expect(await draft.text()).toContain("Rascunho para revisão técnica");
  await click("Comparação");
  await page
    .locator("tbody")
    .getByText("Intermediário", { exact: true })
    .click();
  await click("Verificar por testes");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await page
    .locator("tbody")
    .getByText("Intermediário", { exact: true })
    .click();
  await page.getByText("Registrar revisão externa").click();
  await page
    .getByLabel("Responsável pela decisão")
    .fill("Engenheira convidada");
  await page
    .getByLabel("Registro ou protocolo externo")
    .fill("Ata simulada 2026");
  await page.locator('select[name="proof"]').selectOption({ index: 1 });
  await page.getByLabel(/Confirmo que o documento comprova/).check();
  await click("Registrar decisão externa");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await page
    .locator("tbody")
    .getByText("Intermediário", { exact: true })
    .click();
  await expect(page.getByRole("dialog")).toContainText("Ata simulada 2026");
  await click("Fechar");
  await expect(page.getByRole("button", { name: "Graphify" })).toHaveCount(0);
  expect((await page.request.get("/api/graph")).status()).toBe(404);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    1366,
  );
  expect(errors).toEqual([]);
});

test("calibra o terminal e compara métricas externas", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Estudos e modelos" }).click();
  await page
    .getByLabel("Disciplina ou análise")
    .selectOption("terminal_validation");
  await expect(
    page.getByRole("link", { name: /Baixar observações sintéticas/ }),
  ).toBeVisible();
  await page
    .getByLabel("Arquivo autorizado")
    .setInputFiles("examples/observacoes-terminal.csv");
  await page.getByLabel(/Fonte, versão/).fill("Dados sintéticos");
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(
    page.getByText(/erros de espera calculados nos 3 passageiros/i),
  ).toBeVisible();
  await expect(
    page.getByRole("row").filter({ hasText: "Calibrado" }),
  ).toContainText("40");
  await page.getByRole("button", { name: "Novo estudo" }).click();
  await page.getByLabel("Disciplina ou análise").selectOption("external");
  await page
    .getByLabel("Arquivo autorizado")
    .setInputFiles("examples/metricas-externas.csv");
  await page.getByLabel(/Fonte, versão/).fill("Resultados sintéticos");
  await page.getByRole("button", { name: "Executar estudo" }).click();
  await expect(page.getByText(/2 métrica\(s\) comparada/)).toBeVisible();
  await expect(page.getByRole("row").filter({ hasText: "420" })).toContainText(
    "407",
  );
});

test("sobrepõe revisões GeoJSON e identifica mudanças", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Estudos e modelos" }).click();
  const first = [
    { id: "A", name: "Marco inicial", x: -38 },
    { id: "B", name: "Marco anterior", x: -37.99 },
  ];
  const second = [
    { id: "C", name: "Marco adicional", x: -38.005 },
    { id: "A", name: "Marco movido", x: -38.002 },
  ];
  for (const [i, points] of [first, second].entries()) {
    await page.getByLabel("Disciplina ou análise").selectOption("geo");
    await page.getByLabel("Nome do estudo").fill("Revisão GIS " + (i + 1));
    await page.getByLabel("Arquivo autorizado").setInputFiles({
      name: "marcos.geojson",
      mimeType: "application/geo+json",
      buffer: Buffer.from(
        JSON.stringify({
          type: "FeatureCollection",
          features: points.map((p) => ({
            type: "Feature",
            id: p.id,
            properties: { name: p.name },
            geometry: { type: "Point", coordinates: [p.x, -3.5] },
          })),
        }),
      ),
    });
    await page.getByLabel(/Fonte, versão/).fill("Exemplo sintético");
    await page.getByRole("button", { name: "Executar estudo" }).click();
    await expect(
      page.getByRole("heading", { name: "Revisão GIS " + (i + 1) }),
    ).toBeVisible();
    if (i === 0)
      await page.getByRole("button", { name: "Novo estudo" }).click();
  }
  const selector = page.getByLabel("Comparar com");
  const old = await selector
    .getByRole("option", { name: /Revisão GIS 1/ })
    .getAttribute("value");
  expect(old).toBeTruthy();
  await selector.selectOption(old!);
  await expect(page.getByText("Alterado · Marco movido")).toBeVisible();
  await expect(page.getByText("Removido · Marco anterior")).toBeVisible();
  await expect(page.getByText("Incluído · Marco adicional")).toBeVisible();
  await expect(page.locator("svg.map circle")).toHaveCount(4);
});
test("IFC, IDS, BCF, GeoJSON e comparação externa", async ({ page }) => {
  test.setTimeout(75000);
  await page.goto("/");
  await page.getByRole("button", { name: "Estudos e modelos" }).click();
  for (const [kind, file, expected] of [
    ["ifc", "parede.ifc", "Paredes identificadas"],
    ["geo", "camadas.geojson", "Eixo sintético"],
    ["external", "externo.json", "Referência sintética independente"],
  ]) {
    await page.getByLabel("Disciplina ou análise").selectOption(kind);
    await page
      .getByLabel("Arquivo autorizado")
      .setInputFiles("examples/" + file);
    if (kind === "geo") await page.getByLabel(/Sobrepor P95/).check();
    if (kind === "ifc")
      await page
        .getByLabel("Requisitos IDS")
        .setInputFiles("examples/parede.ids");
    if (kind === "ifc") {
      await page
        .getByText("Sobrepor espera calculada em componentes IFC")
        .click();
      await page
        .getByLabel("Vínculos por GUID em JSON")
        .fill('{"0cejswBOD0qhBNAoXQg1Le":7}');
    }
    if (kind === "external")
      await page
        .getByLabel("Cenário de referência")
        .selectOption({ label: "Intermediário" });
    await page.getByLabel(/Fonte, versão/).fill("Demonstração sintética");
    await page.getByRole("button", { name: "Executar estudo" }).click();
    await expect(
      page.getByText(expected, { exact: false }).first(),
    ).toBeVisible({ timeout: 18000 });
    if (kind === "ifc") {
      await expect(page.locator("canvas")).toBeVisible({ timeout: 8000 });
      await expect(page.locator(".ifc-palette")).toContainText(
        "P95 do cenário vinculado",
      );
      await expect(
        page.getByRole("row").filter({ hasText: "0cejswBOD0qhBNAoXQg1Le" }),
      ).toContainText("407");
      await page.getByLabel("Responsável").fill("Lia");
      await page.getByLabel("Justificativa").fill("Conferir dimensões");
      await page.getByRole("button", { name: "Registrar revisão" }).click();
      const download = page.waitForEvent("download");
      await page.getByText("Exportar apontamentos BCF").click();
      expect((await download).suggestedFilename()).toContain("bcfzip");
    }
    if (kind === "geo") await expect(page.getByText("P95 407 s")).toBeVisible();
    await page.getByRole("button", { name: "Novo estudo" }).click();
  }
});
