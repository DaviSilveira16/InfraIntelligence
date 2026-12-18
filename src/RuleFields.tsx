import { useState } from "react";
import type { Base } from "./model";

type Source = { id: number; title: string; kind: string };

function example(kind: string) {
  const common = {
    version: 1,
    severity: "erro",
    reference: "Premissa de conferência sintética",
  };
  if (kind === "dataset")
    return [
      { ...common, id: "ID", field: "id", operation: "required" },
      { ...common, id: "ID-UNICO", field: "id", operation: "unique" },
      {
        ...common,
        id: "SERVICO",
        field: "atendimento_s",
        operation: "range",
        minimum: 1,
        maximum: 3600,
        unit: "s",
      },
    ];
  if (kind === "checkin_optimization")
    return [
      {
        ...common,
        id: "P95",
        field: "P95 (s)",
        operation: "range",
        minimum: 0,
        maximum: 10,
        unit: "min",
      },
      {
        ...common,
        id: "CUSTO",
        field: "Custo (R$)",
        operation: "dimension",
        unit: "centavos BRL",
      },
    ];
  if (kind === "economics")
    return [
      { ...common, id: "VPL", field: "VPL (R$)", operation: "required" },
      {
        ...common,
        id: "VPL-UNIDADE",
        field: "VPL (R$)",
        operation: "dimension",
        unit: "R$",
      },
    ];
  return [
    {
      ...common,
      id: "REVISAO",
      field: "Indicador a revisar",
      operation: "review",
      severity: "revisão humana",
    },
  ];
}

export function RuleFields({
  dataset,
  sources,
}: {
  dataset: Base | null;
  sources: Source[];
}) {
  const choices = [
    ...(dataset
      ? [
          {
            id: `dataset:${dataset.id}`,
            title: `Base #${dataset.id} · ${dataset.filename}`,
            kind: "dataset",
          },
        ]
      : []),
    ...sources
      .filter((s) => s.kind !== "rules")
      .map((s) => ({
        id: `study:${s.id}`,
        title: `Estudo #${s.id} · ${s.title}`,
        kind: s.kind,
      })),
  ];
  const [target, choose] = useState("");
  const active = choices.find((c) => c.id === target) ?? choices[0];
  if (!active)
    return <p>Importe uma base ou execute um estudo para validar.</p>;
  return (
    <>
      <label>
        Origem da validação
        <select
          name="ruleTarget"
          value={active.id}
          onChange={(e) => choose(e.target.value)}
        >
          {choices.map((c) => (
            <option key={c.id} value={c.id}>
              {c.title}
            </option>
          ))}
        </select>
      </label>
      <label>
        Validação anterior (para acompanhar correções)
        <select name="previousValidation">
          <option value="">Primeira verificação</option>
          {sources
            .filter((s) => s.kind === "rules")
            .map((s) => (
              <option key={s.id} value={s.id}>
                #{s.id} · {s.title}
              </option>
            ))}
        </select>
      </label>
      <label>
        Regras parametrizadas
        <textarea
          key={active.id}
          name="ruleDefinitions"
          required
          rows={14}
          defaultValue={JSON.stringify(example(active.kind), null, 2)}
        />
      </label>
      <p>
        Use id, versão, campo, referência e severidade (erro, alerta,
        inconsistência ou revisão humana). Operações: required, unique, range
        (minimum/maximum, unit opcional), dimension (unit), equals (expected) e
        review. Para evidência aceita, informe document com sid e item do
        documento.
      </p>
    </>
  );
}

export function ruleParams(data: Record<string, FormDataEntryValue>) {
  const [kind, id] = String(data.ruleTarget).split(":");
  return {
    target: { kind, id: Number(id) },
    rules: JSON.parse(String(data.ruleDefinitions)),
    previous_validation: data.previousValidation
      ? Number(data.previousValidation)
      : null,
  };
}
