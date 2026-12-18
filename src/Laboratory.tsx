import { useEffect, useState, type FormEvent } from "react";
import { api, date, fmt, type State } from "./model";
import { Download, Play, RotateCcw, Square } from "lucide-react";
type Job = {
  id: number;
  dataset: number;
  status: string;
  done: number;
  total: number;
  error: string;
  created: string;
};
type Summary = {
  desks: number;
  n: number;
  p05: number;
  median: number;
  p95: number;
  worst: number;
  anomalies?: number[];
  risk: number;
  present: number;
  net: number;
  cost05: number;
  cost95: number;
  loss: number;
  priceR: number | null;
  investmentR: number | null;
  demandR: number | null;
  serviceR: number | null;
  inputR: number | null;
  sobol?: Record<
    "p95" | "present",
    { factor: string; first: number | null; total: number | null }[]
  > | null;
};
type Detail = Job & {
  summary: Summary[];
  robust: number | null;
  config: {
    method: string;
    source: string;
    seed: number;
    costClass?: string;
    costReference?: string;
    distribution?: string;
    dependence?: number;
    optimization?: { id: number; sha256: string; result_sha256: string };
    target_s?: number;
    rate?: number;
    budget_cents?: number | null;
    spread?: number;
    financial?: number;
    adaptive_parent?: { id: number; center: number; criterion: string };
  };
  trials: {
    demand: number;
    service: number;
    p95: number;
    desks: number;
    price?: number;
    investment?: number;
    present: number;
  }[];
};
type Plan = {
  teams: number;
  evaluations: number;
  per_team: number;
  active_factors: number;
  reference_grid: number | null;
  strata: number | null;
};
type OptimizationSource = {
  id: number;
  title: string;
  kind: string;
  dataset_id: number;
  minimum: number;
  maximum: number;
  target_s: number;
  rate_cents: number;
  budget_cents: number | null;
};
const fields = [
  ["low", "Mínimo de balcões", 5, 1, 64],
  ["high", "Máximo de balcões", 9, 1, 64],
  ["replicas", "Réplicas por equipe", 20, 1, 256],
  ["spread", "Demanda e serviço (± %)", 15, 0, 50],
  ["financial", "Preços e CAPEX (± %)", 10, 0, 50],
  ["seed", "Semente", 427, 1, 2147483647],
  ["shifts", "Turnos por ano", 365, 1, 2190],
  ["years", "Horizonte (anos)", 5, 1, 100],
  ["interest", "Taxa anual (%)", 8, 0, 100],
  ["capex", "CAPEX por balcão (R$)", 15000, 0, 1e9],
  ["maintenance", "Manutenção anual por balcão (R$)", 800, 0, 1e9],
  ["benefit", "Benefício anual total (R$)", 600000, 0, 1e9],
  ["cpu", "CPU alvo (% de um núcleo)", 80, 1, 100],
  ["memory", "Memória (MiB)", 256, 32, 4096],
  ["seconds", "Prazo por tentativa (s)", 120, 1, 3600],
] as const;
export function Laboratory({ state }: { state: State }) {
  const [costClass, classify] = useState("Ilustrativo");
  const pid = state.project.id;
  const [jobs, list] = useState<Job[]>([]);
  const [job, select] = useState<number>();
  const [detail, display] = useState<Detail>();
  const [method, choose] = useState("lhs");
  const [error, fail] = useState("");
  const [draft, configure] = useState(true);
  const [busy, wait] = useState(false);
  const [preview, setPreview] = useState<Plan>();
  const [refresh, reload] = useState(0);
  const [optimizations, setOptimizations] = useState<OptimizationSource[]>([]);
  const [optimizationId, selectOptimization] = useState(0);
  const linked = optimizations.find(
    (s) => s.id === optimizationId && s.dataset_id === state.dataset?.id,
  );
  useEffect(() => {
    let live = true;
    api<OptimizationSource[]>(`studies?pid=${pid}`)
      .then((items) => {
        if (live)
          setOptimizations(
            items.filter((s) => s.kind === "checkin_optimization"),
          );
      })
      .catch((e) => {
        if (live) fail(String(e));
      });
    return () => {
      live = false;
    };
  }, [pid]);
  useEffect(() => {
    let live = true,
      timer: number;
    async function read() {
      try {
        const items = await api<Job[]>("jobs?pid=" + pid);
        const selected = job ?? items[0]?.id;
        const data = selected
          ? await api<Detail>("jobs?pid=" + pid + "&id=" + selected)
          : undefined;
        if (!live) return;
        list(items);
        display(data);
        if (items.some((j) => ["Na fila", "Executando"].includes(j.status)))
          timer = window.setTimeout(read, 500);
      } catch (e) {
        if (live) fail(String(e));
      }
    }
    void read();
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [pid, job, refresh]);
  async function action(jid: number, action: string) {
    try {
      fail("");
      await api("action", { pid, jid, action });
      reload((x) => x + 1);
    } catch (e) {
      fail(String(e));
    }
  }
  async function refine(jid: number) {
    wait(true);
    fail("");
    try {
      const result = await api<{ id: number }>("job-refine", { pid, jid });
      select(result.id);
      configure(false);
      reload((x) => x + 1);
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    fail("");
    wait(true);
    const values = Object.fromEntries(new FormData(e.currentTarget));
    try {
      const request = {
        pid,
        did: state.dataset?.id,
        method,
        source: values.source,
        costClass,
        costReference: values.costReference,
        distribution: values.distribution,
        dependence: Number(values.dependence ?? 0),
        optimization_study: linked?.id,
        ...Object.fromEntries(
          fields.map(([key, , fallback]) => [
            key,
            Number(values[key] ?? fallback),
          ]),
        ),
      };
      if (
        (e.nativeEvent as SubmitEvent).submitter?.getAttribute("value") ===
        "preview"
      ) {
        setPreview(await api<Plan>("job-plan", request));
        return;
      }
      const result = await api<{ id: number }>("job", request);
      select(result.id);
      configure(false);
      reload((x) => x + 1);
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  return (
    <>
      {error && <div className="error">{error}</div>}
      {state.dataset && (
        <section className="panel pad">
          <div className="row between">
            <h2>Planejamento de experimentos</h2>
            <button onClick={() => configure(!draft)}>
              {draft ? "Recolher" : "Novo lote"}
            </button>
          </div>
          {draft && (
            <form onSubmit={submit} onChange={() => setPreview(undefined)}>
              <p>
                Base #{state.dataset.id} · {state.dataset.count} passageiros ·
                P95 ≤ {linked ? linked.target_s : state.dataset.limit * 60} s ·{" "}
                {fmt((linked?.rate_cents ?? state.dataset.rate) / 100, 2)}{" "}
                R$/balcão-hora
                {linked?.budget_cents != null &&
                  ` · Orçamento por turno R$ ${fmt(linked.budget_cents / 100, 2)}`}
              </p>
              <div className="fields">
                <label>
                  Otimização de origem (opcional)
                  <select
                    value={linked?.id ?? 0}
                    onChange={(e) => selectOptimization(Number(e.target.value))}
                  >
                    <option value={0}>Parâmetros da base de passageiros</option>
                    {optimizations
                      .filter((s) => s.dataset_id === state.dataset?.id)
                      .map((s) => (
                        <option key={s.id} value={s.id}>
                          #{s.id} · {s.title}
                        </option>
                      ))}
                  </select>
                </label>
                <label>
                  Método
                  <select
                    value={method}
                    onChange={(e) => choose(e.target.value)}
                  >
                    <option value="grade">Grade determinística</option>
                    <option value="lhs">Latin Hypercube</option>
                    <option value="monte">Monte Carlo</option>
                    <option value="sensibilidade">Sensibilidade local</option>
                    <option value="global">
                      Sensibilidade global de Sobol
                    </option>
                    <option value="doe">
                      DOE fatorial de dois níveis e centro
                    </option>
                  </select>
                </label>
                {["lhs", "monte", "global"].includes(method) && (
                  <label>
                    Distribuição dos fatores
                    <select name="distribution">
                      <option value="uniforme">Uniforme</option>
                      <option value="triangular">Triangular simétrica</option>
                    </select>
                  </label>
                )}
                {["lhs", "monte"].includes(method) && (
                  <label>
                    Dependência entre demanda e serviço (−1 a 1)
                    <input
                      name="dependence"
                      type="number"
                      min={-1}
                      max={1}
                      step=".01"
                      defaultValue={0}
                      required
                    />
                  </label>
                )}
                {fields
                  .filter(
                    ([key]) =>
                      !(
                        ["seed", "replicas"].includes(key) &&
                        ["grade", "sensibilidade", "doe"].includes(method)
                      ) &&
                      !(
                        ["spread", "financial"].includes(key) &&
                        method === "grade"
                      ),
                  )
                  .map(([key, title, value, min, max]) => (
                    <label
                      key={
                        key === "low" || key === "high"
                          ? key + "-" + linked?.id
                          : key
                      }
                    >
                      {method === "global" && key === "replicas"
                        ? "Amostras por matriz de base"
                        : title}
                      <input
                        name={key}
                        type="number"
                        min={
                          method === "global" && key === "replicas" ? 16 : min
                        }
                        max={max}
                        step={
                          [
                            "interest",
                            "capex",
                            "maintenance",
                            "benefit",
                            "spread",
                            "financial",
                          ].includes(key)
                            ? ".01"
                            : 1
                        }
                        required
                        defaultValue={
                          key === "low" && linked
                            ? linked.minimum
                            : key === "high" && linked
                              ? linked.maximum
                              : value
                        }
                      />
                    </label>
                  ))}
              </div>
              <div className="fields">
                <label>
                  Situação declarada dos custos
                  <select
                    value={costClass}
                    onChange={(e) => classify(e.target.value)}
                  >
                    {["Ilustrativo", "Orçamento", "Aprovado externamente"].map(
                      (v) => (
                        <option key={v}>{v}</option>
                      ),
                    )}
                  </select>
                </label>
                {costClass !== "Ilustrativo" && (
                  <label>
                    Referência documental dos valores
                    <input name="costReference" required maxLength={180} />
                  </label>
                )}
              </div>
              <label>
                Fonte dos custos e justificativa das hipóteses
                <input
                  name="source"
                  required
                  key={costClass}
                  defaultValue={
                    costClass === "Ilustrativo"
                      ? "Exemplo sintético para testar a variação de demanda e serviço"
                      : ""
                  }
                  maxLength={180}
                />
              </label>
              <p>
                {method === "sensibilidade"
                  ? "Uma avaliação nominal e duas por fator. Com variação financeira, são nove por equipe."
                  : method === "grade"
                    ? "Uma avaliação por equipe com o fluxo original."
                    : method === "doe"
                      ? "Combinações fatoriais dos níveis mínimo e máximo de cada fator ativo e um ponto central."
                      : method === "global"
                        ? "Duas matrizes independentes e uma matriz combinada por fator ativo. Os índices estimam efeitos principais e totais sobre a espera e o custo."
                        : "Escolha a forma da distribuição e a dependência entre demanda e duração. Preços anuais e investimento inicial usam amostras independentes."}{" "}
                Até 1.024 avaliações. Os preços anuais afetam operação e
                manutenção. Benefício fixo. A situação dos custos é informada
                pelo usuário.
              </p>
              <div className="actions">
                <button disabled={busy} className="primary">
                  <Play />
                  Iniciar lote
                </button>
                <button disabled={busy} value="preview">
                  Conferir tamanho do lote
                </button>
              </div>
              {preview && (
                <div className="entry">
                  <p>
                    {fmt(preview.evaluations, 0)} avaliações planejadas ·{" "}
                    {preview.teams} equipes · {preview.per_team} avaliações por
                    equipe.
                  </p>
                  {preview.strata && (
                    <p>
                      Latin Hypercube cobre {preview.strata} estratos por fator
                      ativo em {preview.active_factors} fatores.
                    </p>
                  )}
                  {preview.reference_grid !== null && (
                    <p>
                      Uma grade teórica com o mesmo número de níveis por fator e
                      cruzamento completo teria {fmt(preview.reference_grid, 0)}{" "}
                      avaliações.
                    </p>
                  )}
                </div>
              )}
            </form>
          )}
        </section>
      )}
      {!state.dataset && <p>Importe uma base de passageiros para iniciar.</p>}
      {jobs.length > 0 && (
        <section className="panel pad">
          <h2>Lotes do projeto</h2>
          {jobs.map((j) => (
            <div key={j.id} className="entry row between wrap">
              <button
                className="plain"
                onClick={() => {
                  select(j.id);
                  configure(false);
                }}
              >
                Lote #{j.id} · Base #{j.dataset}
              </button>
              <small>{date(j.created)}</small>
              <progress max={j.total} value={j.done} />
              <span>
                {j.status} · {j.done}/{j.total}
              </span>
              {["Executando", "Na fila"].includes(j.status) ? (
                <button onClick={() => action(j.id, "cancel")}>
                  <Square />
                  Cancelar
                </button>
              ) : (
                j.status !== "Concluído" && (
                  <button onClick={() => action(j.id, "resume")}>
                    <RotateCcw />
                    Retomar
                  </button>
                )
              )}
              {j.error && <div className="error">{j.error}</div>}
            </div>
          ))}
        </section>
      )}
      {detail && (
        <section className="panel pad">
          <div className="row between wrap">
            <h2>
              Lote #{detail.id} · {detail.config.method}
            </h2>
            <a href={"/api/jobs?pid=" + pid + "&id=" + detail.id + "&export=1"}>
              <Download />
              Exportar resultados
            </a>
          </div>
          <p>
            {detail.status === "Concluído"
              ? detail.robust
                ? "Menor custo presente entre as equipes que atenderam à meta em todas as avaliações • " +
                  detail.robust +
                  " balcões."
                : "Nenhuma equipe atendeu à meta em todas as avaliações."
              : "Resultados parciais."}{" "}
            {detail.config.costClass ?? "Ilustrativo"} · {detail.config.source}{" "}
            {detail.config.costReference}
          </p>
          {detail.config.optimization && (
            <p>
              Otimização de origem #{detail.config.optimization.id} · P95 ≤{" "}
              {detail.config.target_s} s · tarifa R${" "}
              {fmt((detail.config.rate ?? 0) / 100, 2)} por balcão-hora ·{" "}
              {detail.config.budget_cents == null
                ? "Sem teto de custo"
                : `Teto por turno R$ ${fmt(detail.config.budget_cents / 100, 2)}`}
            </p>
          )}
          {detail.config.adaptive_parent && (
            <p>
              Busca adaptativa do lote #{detail.config.adaptive_parent.id} ·
              centro {detail.config.adaptive_parent.center} balcões ·{" "}
              {detail.config.adaptive_parent.criterion}.
            </p>
          )}
          {detail.status === "Concluído" &&
            detail.config.method !== "grade" &&
            !!(detail.config.spread || detail.config.financial) && (
              <button
                type="button"
                disabled={busy}
                onClick={() => void refine(detail.id)}
              >
                Refinar a busca em novo lote LHS
              </button>
            )}
          {["lhs", "monte", "global"].includes(detail.config.method) && (
            <p>
              Distribuição {detail.config.distribution ?? "uniforme"} ·
              Dependência latente {fmt(detail.config.dependence ?? 0, 2)}
            </p>
          )}
          {detail.summary.length > 0 && (
            <>
              <h3>Dispersão do P95 de espera</h3>
              <div className="ranges">
                {detail.summary.map((s) => {
                  const max = Math.max(
                    1,
                    ...detail.summary.map((t) => t.worst),
                  );
                  return (
                    <div className="row" key={s.desks}>
                      <span>{s.desks} balcões</span>
                      <div
                        className="track"
                        title="Percentis 5, 50 e 95 entre avaliações"
                      >
                        <i
                          style={{
                            left: (s.p05 / max) * 100 + "%",
                            width: ((s.p95 - s.p05) / max) * 100 + "%",
                          }}
                        />
                        <b style={{ left: (s.median / max) * 100 + "%" }} />
                      </div>
                      <span>
                        {fmt(s.p05 / 60)} – {fmt(s.p95 / 60)} min
                      </span>
                    </div>
                  );
                })}
              </div>
              <small>
                Faixa do 5º ao 95º percentil entre avaliações, com mediana em
                verde escuro. Escala de 0 a{" "}
                {fmt(Math.max(1, ...detail.summary.map((s) => s.worst)) / 60)}{" "}
                min.
              </small>
              <div className="scroll">
                <table>
                  <thead>
                    <tr>
                      {[
                        "Balcões",
                        "Réplicas",
                        "Pior P95 (s)",
                        "Réplicas atípicas",
                        "Violações",
                        "Custo presente (R$)",
                        "VPL (R$)",
                        "Custo P05–P95 (R$)",
                        "VPL negativo",
                        "r preços",
                        "r CAPEX",
                        "r demanda",
                        "r serviço",
                        "r demanda × serviço",
                      ].map((x) => (
                        <th key={x}>{x}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {detail.summary.map((s) => (
                      <tr key={s.desks}>
                        <td>{s.desks}</td>
                        <td>{s.n}</td>
                        <td>{s.worst}</td>
                        <td>
                          {s.anomalies?.length ? s.anomalies.join(", ") : "—"}
                        </td>
                        <td>{fmt(s.risk * 100)}%</td>
                        <td>{fmt(s.present, 2)}</td>
                        <td>{fmt(s.net, 2)}</td>
                        <td>
                          {fmt(s.cost05, 2)} – {fmt(s.cost95, 2)}
                        </td>
                        <td>{fmt(s.loss * 100)}%</td>
                        <td>{s.priceR === null ? "—" : fmt(s.priceR, 2)}</td>
                        <td>
                          {s.investmentR === null ? "—" : fmt(s.investmentR, 2)}
                        </td>
                        <td>{s.demandR === null ? "—" : fmt(s.demandR, 2)}</td>
                        <td>
                          {s.serviceR === null ? "—" : fmt(s.serviceR, 2)}
                        </td>
                        <td>{s.inputR == null ? "—" : fmt(s.inputR, 2)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p>
                Violações indicam a fração observada no lote. O coeficiente de
                Pearson r relaciona demanda e serviço ao P95, preços e CAPEX ao
                custo presente. VPL negativo indica a fração de avaliações com
                perda. VPL considera o benefício anual informado menos os custos
                descontados. Réplicas atípicas são sinalizadas pelo intervalo
                interquartil do P95 (1,5 IQR, mínimo de oito avaliações
                nominais).
              </p>
              {detail.config.method === "global" && (
                <GlobalSensitivity key={detail.id} summaries={detail.summary} />
              )}
              {detail.config.method === "sensibilidade" && (
                <div className="scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Balcões</th>
                        <th>Demanda ×</th>
                        <th>Serviço ×</th>
                        <th>Preços ×</th>
                        <th>CAPEX ×</th>
                        <th>Custo presente (R$)</th>
                        <th>P95 (s)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {detail.trials.map((t, i) => (
                        <tr key={i}>
                          <td>{t.desks}</td>
                          <td>{fmt(t.demand, 3)}</td>
                          <td>{fmt(t.service, 3)}</td>
                          <td>{fmt(t.price ?? 1, 3)}</td>
                          <td>{fmt(t.investment ?? 1, 3)}</td>
                          <td>{fmt(t.present, 2)}</td>
                          <td>{t.p95}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
        </section>
      )}
    </>
  );
}

const factorNames: Record<string, string> = {
  demand: "Demanda",
  service: "Serviço",
  price: "Preços anuais",
  investment: "CAPEX",
};

function GlobalSensitivity({ summaries }: { summaries: Summary[] }) {
  const [selected, select] = useState<number>();
  const [metric, change] = useState<"p95" | "present">("p95");
  const complete = summaries.filter((summary) => summary.sobol);
  const active =
    complete.find((summary) => summary.desks === selected) ?? complete[0];
  return (
    <section className="sensitivity">
      <h3>Sensibilidade global de Sobol</h3>
      {!active ? (
        <p>
          Os índices aparecem quando todas as avaliações de uma equipe forem
          concluídas.
        </p>
      ) : (
        <>
          <div className="fields">
            <label>
              Equipe para análise
              <select
                value={active.desks}
                onChange={(e) => select(+e.target.value)}
              >
                {complete.map((summary) => (
                  <option key={summary.desks} value={summary.desks}>
                    {summary.desks} balcões
                  </option>
                ))}
              </select>
            </label>
            <label>
              Indicador de sensibilidade
              <select
                value={metric}
                onChange={(e) => change(e.target.value as "p95" | "present")}
              >
                <option value="p95">P95 de espera</option>
                <option value="present">Custo presente</option>
              </select>
            </label>
          </div>
          <p>
            Efeito principal em verde. Efeito total em azul, incluindo
            interações. As barras usam a escala de 0 a 100%. O valor estimado
            pode sair dessa faixa em amostras pequenas.
          </p>
          {active.sobol![metric].map((index) => (
            <div className="sensitivity-row" key={index.factor}>
              <strong>{factorNames[index.factor]}</strong>
              {(["first", "total"] as const).map((kind) => {
                const value = index[kind];
                const label = kind === "first" ? "Principal" : "Total";
                return (
                  <div className="sensitivity-item" key={kind}>
                    <meter
                      min={0}
                      max={1}
                      value={Math.max(0, Math.min(value ?? 0, 1))}
                      aria-label={label + " · " + factorNames[index.factor]}
                      className={kind}
                    />
                    <span>
                      {label} {value == null ? "—" : fmt(value * 100, 1) + "%"}
                    </span>
                  </div>
                );
              })}
            </div>
          ))}
          <small>
            Faixas, médias e violações usam as duas amostras de base. A
            indicação de viabilidade considera também as combinações usadas no
            cálculo de sensibilidade.
          </small>
        </>
      )}
    </section>
  );
}
