import { useState } from "react";
import { api, fmt, money, type Run, type State } from "./model";

type ParetoData = {
  runs: (Pick<Run, "id" | "name" | "desks"> & {
    result: Pick<Run["result"], "cost" | "p95" | "feasible">;
  })[];
  frontier: number[];
};

export function Pareto({ state }: { state: ParetoData }) {
  const { runs, frontier } = state;
  const maxWait = Math.max(1, ...runs.map((r) => r.result.p95));
  const high = Math.max(1, ...runs.map((r) => r.result.cost));
  const low = Math.min(...runs.map((r) => r.result.cost));
  const x = (cost: number) =>
    90 + ((cost - low) * 640) / Math.max(1, high - low);
  const y = (wait: number) => 222 - (184 * wait) / maxWait;
  const points = runs
    .filter((r) => frontier.includes(r.id))
    .sort((a, b) => a.result.cost - b.result.cost);
  return (
    <section className="panel pad">
      <h2>Custo e espera</h2>
      <p>
        A linha liga as alternativas viáveis da fronteira de Pareto. Cinza
        indica uma opção dominada e vermelho indica violação de restrições.
      </p>
      <svg viewBox="0 0 800 294" width="100%" aria-label="Fronteira de Pareto">
        {[0, 0.25, 0.5, 0.75, 1].map((f) => (
          <g key={f}>
            <line
              x1={90}
              x2={730}
              y1={y(f * maxWait)}
              y2={y(f * maxWait)}
              stroke="var(--line)"
            />
            <text x={78} y={y(f * maxWait) + 4} textAnchor="end">
              {fmt((f * maxWait) / 60)}
            </text>
          </g>
        ))}
        <text x="90" y="15">
          P95 (min)
        </text>
        <polyline
          fill="none"
          stroke="var(--series1)"
          strokeWidth="2"
          points={points
            .map((r) => x(r.result.cost) + "," + y(r.result.p95))
            .join(" ")}
        />
        {runs.map((r) => (
          <g key={r.id}>
            <circle
              cx={x(r.result.cost)}
              cy={y(r.result.p95)}
              r="6"
              fill={
                !r.result.feasible
                  ? "var(--danger)"
                  : frontier.includes(r.id)
                    ? "var(--series1)"
                    : "#8495aa"
              }
            >
              <title>
                {r.name} · {money(r.result.cost)} · {r.result.p95} s
              </title>
            </circle>
            {runs.length < 12 && (
              <text
                textAnchor="middle"
                x={x(r.result.cost)}
                y={y(r.result.p95) - 11}
              >
                {r.desks} balcões
              </text>
            )}
          </g>
        ))}
        <text x="90" y="252" textAnchor="middle">
          {money(low)}
        </text>
        <text x="730" y="252" textAnchor="middle">
          {money(high)}
        </text>
        <text x="410" y="277" textAnchor="middle">
          Custo por turno (R$)
        </text>
      </svg>
    </section>
  );
}

export function Revisions({ state }: { state: State }) {
  const [other, select] = useState<State>();
  const [error, fail] = useState("");
  const base = state.dataset;
  if (!base || state.versions.length < 2) return null;
  const keys = [
    ...new Set([...state.runs, ...(other?.runs ?? [])].map((r) => r.desks)),
  ].sort((a, b) => a - b);
  return (
    <section className="panel pad">
      <h2>Comparar bases</h2>
      <form>
        <label>
          Comparar a base #{base.id} com
          <select
            value={other?.dataset?.id ?? ""}
            onChange={(e) => {
              fail("");
              api("state?pid=" + state.project.id + "&did=" + e.target.value)
                .then(select)
                .catch((e) => fail(String(e)));
            }}
          >
            <option disabled value="">
              Selecione uma versão
            </option>
            {state.versions
              .filter((v) => v.id !== base.id)
              .map((v) => (
                <option key={v.id} value={v.id}>
                  #{v.id} · {v.filename}
                </option>
              ))}
          </select>
        </label>
      </form>
      {error && <p>{error}</p>}
      {other?.dataset && (
        <>
          <p>
            Base #{base.id} → #{other.dataset.id} · Passageiros {base.count} →{" "}
            {other.dataset.count} · Meta {base.limit} → {other.dataset.limit}{" "}
            min · Tarifa {money(base.rate)} → {money(other.dataset.rate)} ·{" "}
            {base.sha256 === other.dataset.sha256
              ? "Arquivo idêntico"
              : "Arquivo diferente"}
          </p>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>Balcões</th>
                  <th>P95 original (s)</th>
                  <th>P95 comparado (s)</th>
                  <th>Variação (s)</th>
                  <th>Variação de custo</th>
                </tr>
              </thead>
              <tbody>
                {keys.map((k) => {
                  const a = state.runs.find((r) => r.desks === k)?.result,
                    b = other.runs.find((r) => r.desks === k)?.result;
                  return (
                    <tr key={k}>
                      <td>{k}</td>
                      <td>{a?.p95 ?? "—"}</td>
                      <td>{b?.p95 ?? "—"}</td>
                      <td>{a && b ? b.p95 - a.p95 : "—"}</td>
                      <td>{a && b ? money(b.cost - a.cost) : "—"}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}
