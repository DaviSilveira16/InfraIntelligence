import { useEffect, useState } from "react";
import { api, money } from "./model";
import type { Optimization } from "./CheckinOptimization";

type Source = { id: number; title: string };
type Entry = Source & { result: { optimization: Optimization } };

function example(model: Optimization) {
  const ordered = [...model.alternatives].sort(
    (a, b) =>
      Number(b.result.feasible) - Number(a.result.feasible) ||
      a.desks - b.desks,
  );
  const selected = ordered.slice(0, 2);
  return {
    discount_pct: 10,
    classification: "ficticio",
    baseline_desks: selected[0].desks,
    alternatives: selected.map((a) => ({
      desks: a.desks,
      periods: [
        { capex: a.desks * 10000, opex: 0, benefit: 0, residual: 0, shifts: 0 },
        ...Array.from({ length: 3 }, (_, i) => ({
          capex: 0,
          opex: 2000,
          benefit: 200000,
          residual: i === 2 ? a.desks * 1000 : 0,
          shifts: 100,
        })),
      ],
    })),
    sensitivity_pct: 10,
    risk: {
      samples: 500,
      seed: 427,
      investment: [0.9, 1, 1.1],
      operation: [0.9, 1, 1.2],
      benefit: [0.8, 1, 1.1],
    },
  };
}

export function EconomicFields({
  pid,
  sources,
}: {
  pid: number;
  sources: Source[];
}) {
  const [chosen, select] = useState(sources[0]?.id ?? 0);
  const sid = sources.some((s) => s.id === chosen)
    ? chosen
    : (sources[0]?.id ?? 0);
  const [entry, show] = useState<Entry>();
  const [error, fail] = useState("");
  useEffect(() => {
    let active = true;
    show(undefined);
    fail("");
    if (sid)
      api<Entry>(`studies?pid=${pid}&id=${sid}`)
        .then((data) => {
          if (active) show(data);
        })
        .catch((e) => {
          if (active) fail(String(e));
        });
    return () => {
      active = false;
    };
  }, [pid, sid]);
  if (!sources.length)
    return (
      <p>
        Execute primeiro um estudo de otimização de recursos de check-in no
        projeto.
      </p>
    );
  return (
    <>
      <label>
        Estudo de otimização vinculado
        <select
          name="optimization_study"
          required
          value={sid}
          onChange={(e) => select(Number(e.target.value))}
        >
          {sources.map((s) => (
            <option key={s.id} value={s.id}>
              #{s.id} · {s.title}
            </option>
          ))}
        </select>
      </label>
      {error && <p className="error">{error}</p>}
      {entry?.id === sid ? (
        <>
          <p>
            Custo por turno registrado:{" "}
            {entry.result.optimization.alternatives
              .map(
                (a) =>
                  `${a.desks} balcões · ${money(a.result.cost)}${a.result.feasible ? "" : " (inviável)"}`,
              )
              .join(" / ")}
          </p>
          <p>
            Valores em BRL. Cada objeto periods corresponde a um ano
            consecutivo, começando no ano zero. Informe CAPEX, outros custos
            operacionais (opex), benefícios, valor residual e turnos de check-in
            (shifts). O custo dos turnos vem do estudo vinculado. O exemplo é
            fictício e pode ser editado integralmente.
          </p>
          <label>
            Fluxo de caixa e premissas econômicas
            <textarea
              name="economicParams"
              rows={18}
              required
              key={sid}
              defaultValue={JSON.stringify(
                example(entry.result.optimization),
                null,
                2,
              )}
            />
          </label>
          <small>
            Classificação: ficticio, estimativa, premissa ou real. Use os
            fatores triangulares [mínimo, moda, máximo], a mesma periodicidade
            anual e o mesmo horizonte para todas as alternativas.
          </small>
        </>
      ) : (
        <p>Carregando alternativas registradas…</p>
      )}
    </>
  );
}
