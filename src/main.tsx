import { useState, useEffect, type FormEvent, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import {
  Plane,
  ChevronDown,
  ChevronRight,
  ChartNoAxesCombined,
  Database,
  Layers3,
  FileText,
  History,
  BookOpen,
  Plus,
  Download,
  Users,
  Timer,
  CheckCheck,
  Wallet,
  Check,
  TriangleAlert,
  Menu,
  X,
  FolderClosed,
  ArrowUpRight,
  CircleHelp,
  Upload,
  FlaskConical,
  PanelsTopLeft,
  Beaker,
  SlidersHorizontal,
} from "lucide-react";
import "@fontsource-variable/inter/index.css";
import { api, fmt, money, date, color, type State, type Run } from "./model";
import { Chart } from "./Chart";
import { Pareto, Revisions } from "./Comparison";
import { ThemePicker } from "./Theme";
import symbol from "./infraway.png";
import { Laboratory } from "./Laboratory";
import ObservationMonitor from "./ObservationMonitor";
import { Studies } from "./Studies";
import { ExternalDecision } from "./Evidence";
import "./style.css";
import "./theme.css";

const pages = [
  "Comparação",
  "Dados de entrada",
  "Cenários",
  "Relatórios",
  "Histórico",
  "Guia do estudo",
  "Experimentos",
  "Estudos e modelos",
];
const icons = [
  ChartNoAxesCombined,
  Database,
  Layers3,
  FileText,
  History,
  BookOpen,
  Beaker,
  PanelsTopLeft,
];
type Modal =
  "project" | "pick" | "run" | "load" | "report" | "detail" | "guide" | null;
function Brand() {
  return (
    <div className="brand">
      <img src={symbol} alt="INFRAWAY" width="32" height="32" />
      InfraIntelligence
    </div>
  );
}
function App() {
  const [state, set] = useState<State>();
  const [page, go] = useState(0);
  const [modal, open] = useState<Modal>(null);
  const [selected, select] = useState<Run>();
  const [error, fail] = useState("");
  const [busy, wait] = useState(false);
  const [menu, toggle] = useState(false);
  const [filter, apply] = useState("Todos");
  const [batch, mode] = useState(false);
  const [mapping, mapColumns] = useState(["id", "chegada_s", "atendimento_s"]);
  const [customMapping, useCustomMapping] = useState(false);
  const [inputUnit, changeUnit] = useState("s");
  const [arrivalMode, setArrivalMode] = useState("relative");
  const [columns, showColumns] = useState<string[]>([]);
  function show(m: Modal) {
    fail("");
    open(m);
    toggle(false);
    mode(false);
  }
  async function suggest(file?: File) {
    if (!file?.size || file.size > 2000000) {
      fail("Escolha um arquivo de até 2 MB.");
      return;
    }
    fail("");
    wait(true);
    try {
      const bytes = new Uint8Array(await file.arrayBuffer());
      const base64 = [];
      const block = 24576;
      for (let i = 0; i < bytes.length; i += block)
        base64.push(btoa(String.fromCharCode(...bytes.subarray(i, i + block))));
      const info = await api<{
        columns: string[];
        fields: string[];
        unit: string | null;
      }>("columns", { name: file.name, file: base64.join("") });
      showColumns(info.columns);
      mapColumns(info.fields);
      changeUnit(info.unit ?? "");
      useCustomMapping(true);
    } catch (e) {
      fail(String(e instanceof Error ? e.message : e));
    } finally {
      wait(false);
    }
  }
  function navigate(n: number) {
    go(n);
    apply("Todos");
    show(null);
    window.scrollTo(0, 0);
  }
  async function update(route: string, body?: unknown, target = 0) {
    wait(true);
    fail("");
    try {
      const next = await api(route, body);
      set(next);
      navigate(next.dataset ? target : 1);
    } catch (e) {
      fail(String(e instanceof Error ? e.message : e));
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    void update("state");
  }, []);
  useEffect(() => {
    function esc(e: KeyboardEvent) {
      if (e.key === "Escape" && !busy) show(null);
    }
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [busy]);
  if (!state) return <main>{error || "Abrindo laboratório…"}</main>;
  const { project: p, dataset: d, runs, versions } = state;
  const latest = !d || versions[0].id === d.id;
  const chosen = runs.find((r) => r.id === state.best);
  const query = "?pid=" + p.id + "&did=" + d?.id;
  const feasible = runs.filter((r) => r.result.feasible);
  const minWait = runs.reduce<Run | undefined>(
    (a, b) => (!a || b.result.p95 < a.result.p95 ? b : a),
    undefined,
  );
  const filtered = runs.filter(
    (r) =>
      filter === "Todos" ||
      (filter === "Viáveis"
        ? r.result.feasible
        : filter === "Inviáveis"
          ? !r.result.feasible
          : filter === "Fronteira"
            ? state.frontier.includes(r.id)
            : r.result.feasible && !state.frontier.includes(r.id)),
  );
  function card(icon: ReactNode, title: string, value: ReactNode, sub: string) {
    return (
      <article className="panel kpi">
        <div className="row">
          <span className="icon">{icon}</span>
          {title}
        </div>
        <strong>{value}</strong>
        <small>{sub}</small>
      </article>
    );
  }
  const add = (
    <button className="primary" onClick={() => show(d ? "run" : "load")}>
      {d ? <Plus /> : <Upload />}
      {d ? "Novo cenário" : "Importar dados"}
    </button>
  );
  const report = (
    <button onClick={() => show("report")}>
      <Download />
      Exportar relatório
    </button>
  );
  const downloads = (
    <div className="actions">
      <a className="primary" href={"/api/report" + query}>
        <Download />
        Relatório HTML
      </a>
      <a href={"/api/json" + query}>
        <Download />
        Dossiê JSON
      </a>
    </div>
  );
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget),
      v = Object.fromEntries(f);
    if (modal === "project") return update("project", v);
    if (modal === "load") {
      const file = v.file as File;
      if (file.size > 2000000) return fail("Arquivo acima de 2 MB.");
      const reader = new FileReader();
      reader.onerror = () => fail("Falha ao ler o arquivo.");
      reader.onload = () =>
        void update(
          "load",
          {
            ...v,
            filename: file.name,
            file: String(reader.result).split(",")[1],
            pid: p.id,
            rate: Math.round(Number(v.rate) * 100),
            limit: Number(v.limit),
            mapping: v.custom
              ? {
                  fields: [v.identifier, v.arrival, v.duration],
                  unit: v.unit,
                  ...(arrivalMode === "iso8601"
                    ? { arrival: "iso8601", start: v.timeReference }
                    : {}),
                }
              : null,
          },
          2,
        );
      reader.readAsDataURL(file);
    }
    if (modal === "run") {
      const first = Number(v.desks),
        last = batch ? Number(v.end) : first;
      if (last < first || last - first >= 32)
        return fail("Use um intervalo crescente com até 32 opções.");
      const desks = Array.from(
        { length: last - first + 1 },
        (_, i) => i + first,
      ).filter((k) => !runs.some((r) => r.desks === k));
      if (!desks.length)
        return fail(
          "Estes balcões já foram simulados. Escolha outra quantidade.",
        );
      return update("run", {
        pid: p.id,
        did: d?.id,
        desks,
        names: batch ? desks.map((k) => k + " balcões") : [v.name],
      });
    }
  }
  const guide = (
    <>
      <h3>Qual equipe atende à meta pelo menor custo?</h3>
      <p>
        Importe as chegadas e durações individuais. A fila começa vazia às 06h.
        Cada passageiro ocupa o primeiro balcão disponível. Empates seguem a
        ordem da base.
      </p>
      <h3>Como interpretar a espera</h3>
      <p>
        A espera vai da chegada ao início do serviço. O P95 é a espera na
        posição ⌈0,95 × passageiros⌉ em ordem crescente. Cada ponto do gráfico
        considera as chegadas de 15 minutos. A tabela considera todo o período.
      </p>
      <h3>Custo e viabilidade</h3>
      <p>
        Todos os balcões ficam abertos por quatro horas ou até o fim do último
        atendimento, o que for maior. O custo multiplica horas, balcões e
        tarifa. A opção de menor custo deve respeitar o limite do P95 global. A
        fronteira reúne opções viáveis sem outra que melhore custo ou P95 sem
        piorar o outro.
      </p>
      <h3>Limites de uso</h3>
      <p>
        Modelo determinístico de demonstração, sem abandono, pausas ou
        prioridades. Tarifas e limites são hipóteses. O estudo exige revisão
        profissional e não autoriza decisões operacionais.
      </p>
    </>
  );
  const table = (
    <section className="panel results">
      <div className="row between">
        <h2>
          Resultados por cenário <span className="count">{runs.length}</span>
        </h2>
        <div className="select">
          <SlidersHorizontal size={15} />
          <select
            aria-label="Filtrar cenários"
            value={filter}
            onChange={(e) => apply(e.target.value)}
          >
            {["Todos", "Viáveis", "Inviáveis", "Fronteira", "Dominados"].map(
              (v) => (
                <option key={v} value={v}>
                  {v === "Todos" ? "Todos os cenários" : v}
                </option>
              ),
            )}
          </select>
          <ChevronDown size={15} />
        </div>
      </div>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {[
                "Cenário",
                "Balcões",
                "Espera média",
                "Espera P95",
                "Ocupação",
                "Custo total",
                "Viabilidade",
                "",
              ].map((h) => (
                <th key={h}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filtered.map((r) => (
              <tr
                key={r.id}
                onClick={() => {
                  select(r);
                  show("detail");
                }}
              >
                <td>
                  <button className="plain">
                    <i style={{ background: color(runs.indexOf(r)) }} />
                    {r.name}
                  </button>
                </td>
                <td>{r.desks}</td>
                <td>{fmt(r.result.mean / 60, 2)} min</td>
                <td>{fmt(r.result.p95 / 60, 2)} min</td>
                <td>{fmt(r.result.utilization * 100)}%</td>
                <td>{money(r.result.cost)}</td>
                <td>
                  <span className={"tag " + (r.result.feasible ? "ok" : "bad")}>
                    {r.result.feasible ? <Check /> : <TriangleAlert />}
                    {r.result.feasible ? "Viável" : "Inviável"}
                  </span>
                </td>
                <td>
                  <ChevronRight size={16} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!filtered.length && <p className="pad">Nenhum cenário neste filtro.</p>}
    </section>
  );
  return (
    <div className={menu ? "app expanded" : "app"}>
      {menu && <div className="veil" onClick={() => toggle(false)} />}
      <aside>
        <Brand />
        <button className="project" onClick={() => show("pick")}>
          <span>
            <FolderClosed />
          </span>
          <div>
            <small>Projeto atual</small>
            <strong>{p.name}</strong>
          </div>
          <ChevronDown />
        </button>
        <nav>
          {[0, 1, 2, 6, 7, 3, 4, 5].map((i) => {
            const n = pages[i];
            const Icon = icons[i];
            return (
              <div key={n}>
                {(i === 0 || i === 4) && (
                  <h4>{i ? "SUPORTE" : "LABORATÓRIO"}</h4>
                )}
                <button
                  className={page === i ? "active" : ""}
                  onClick={() => navigate(i)}
                >
                  <Icon />
                  {n}
                  {i === 2 && <small>{runs.length}</small>}
                </button>
              </div>
            );
          })}
        </nav>
        <div className="bottom">
          <div className="offline">
            <div className="row">
              <span className="led" />
              Ambiente local
            </div>
            <small>Versão 0.8.0</small>
          </div>
          <div className="user row">
            <span className="avatar">
              {p.author
                .split(" ")
                .map((x) => x[0])
                .join("")
                .slice(0, 2)
                .toUpperCase()}
            </span>
            <div>
              <strong>{p.author}</strong>
              <small>Preparação do estudo</small>
            </div>
          </div>
        </div>
      </aside>
      <div className="workspace">
        <header>
          <div className="row crumbs">
            <button
              className="mobile plain"
              onClick={() => toggle(true)}
              aria-label="Menu"
            >
              <Menu />
            </button>
            <Plane />
            <span>{page >= 7 ? "Projeto" : "Aeroportos"}</span>
            <ChevronRight />
            <strong>{page >= 7 ? p.name : "Check-in"}</strong>
          </div>
          <div className="row">
            <ThemePicker />
            <span className="tag synthetic">
              <FlaskConical />
              {page === 7
                ? "Demonstrativo"
                : d?.synthetic
                  ? "Dados sintéticos"
                  : "Demonstrativo"}
            </span>
            <button
              aria-label="Ajuda"
              className="plain help"
              onClick={() => show("guide")}
            >
              <CircleHelp />
            </button>
          </div>
        </header>
        <main>
          <div className="heading row between">
            <div>
              <h1>{page === 0 ? "Comparação de cenários" : pages[page]}</h1>
              <div className="subtitle">
                {page === 7
                  ? "Análises por disciplina, modelos e evidências"
                  : "Dimensionamento de balcões de check-in"}
              </div>
            </div>
            <div className="actions">
              {runs.length > 0 && page === 0 && report}
              {latest &&
                page < 3 &&
                (page === 1 ? (
                  <button className="primary" onClick={() => show("load")}>
                    <Upload />
                    Importar dados
                  </button>
                ) : (
                  add
                ))}
            </div>
          </div>
          {!modal && error && <div className="error">{error}</div>}
          {page === 6 && (
            <>
              <Laboratory key={p.id} state={state} />
              <ObservationMonitor key={"monitor-" + p.id} state={state} />
            </>
          )}
          {page === 7 && <Studies key={p.id} state={state} />}
          {!latest && (
            <div className="notice row between">
              Consulta à base anterior #{d!.id}
              <button onClick={() => update("state?pid=" + p.id)}>
                Voltar à atual
              </button>
            </div>
          )}
          {page === 0 && d && runs.length > 0 && (
            <>
              <div className="cards">
                {card(
                  <Users />,
                  "Passageiros",
                  fmt(d.count, 0),
                  "06:00 – 10:00 · 4 horas",
                )}
                {card(
                  <CheckCheck />,
                  "Cenários viáveis",
                  <>
                    {feasible.length} <em>/ {runs.length}</em>
                  </>,
                  "Limite P95 ≤ " + d.limit + " min",
                )}
                {card(
                  <Timer />,
                  "Menor espera P95",
                  <>
                    {fmt(minWait!.result.p95 / 60, 2)} <em>min</em>
                  </>,
                  minWait!.name,
                )}
                {card(
                  <Wallet />,
                  "Menor custo viável",
                  chosen ? money(chosen.result.cost) : "—",
                  chosen ? chosen.name : "Nenhum cenário viável",
                )}
              </div>
              <Chart key={d.id} runs={runs} limit={d.limit} />
            </>
          )}
          {(page === 0 || page === 2 || page === 3) && !runs.length && (
            <section className="panel pad">
              <h2>
                {d ? "Pronto para simular" : "Base de passageiros necessária"}
              </h2>
              <p>
                {d
                  ? "Crie um cenário individual ou avalie um intervalo de balcões."
                  : "Importe um arquivo ou carregue o exemplo em Dados de entrada."}
              </p>
              <button onClick={() => (d ? show("run") : navigate(1))}>
                {d ? "Configurar cenário" : "Dados de entrada"}
              </button>
            </section>
          )}
          {page === 2 && d && (
            <div className="panel pad">
              <h2>Parâmetros compartilhados</h2>
              <p>
                {d.count} passageiros · P95 ≤ {d.limit} min · {money(d.rate)}{" "}
                por balcão-hora
              </p>
              <p>
                Importe uma nova base para mudar a meta ou tarifa. As versões
                anteriores ficam no histórico.
              </p>
            </div>
          )}
          {(page === 0 || page === 2) && runs.length > 0 && table}
          {page === 2 && runs.length > 1 && <Pareto state={state} />}
          {page === 1 && (
            <>
              <section className="panel pad">
                <h2>
                  {d
                    ? "Base #" + d.id + " · " + d.filename
                    : "Carregue sua primeira base"}
                </h2>
                {d && (
                  <>
                    <p>
                      {d.count} passageiros · {date(d.at)} · {d.origin} ·{" "}
                      {d.license}
                    </p>
                    <p>
                      Limite P95 de {d.limit} min · {money(d.rate)} por
                      balcão-hora
                    </p>
                    <code>SHA-256 {d.sha256}</code>
                    {d.time_anchor && (
                      <p>
                        Início da janela · {d.time_anchor.original} · UTC{" "}
                        {d.time_anchor.utc}
                      </p>
                    )}
                    <p>Validação sem erros. {d.warnings.join(" ")}</p>
                    <a href={"/api/data" + query}>
                      <Download />
                      Dados processados
                    </a>
                  </>
                )}
              </section>
              <section className="panel pad">
                <h2>Formato dos passageiros</h2>
                <p>
                  CSV UTF-8 separado por vírgula, XLSX com uma planilha ou JSON
                  com uma lista de objetos. Até 2 MB e 10.000 registros. Ordene
                  pela chegada.
                </p>
                <p>
                  <b>id</b> · Identificador único
                  <br />
                  <b>chegada_s</b> · Segundos desde 06h (0 a 14399)
                  <br />
                  <b>atendimento_s</b> · Duração em segundos (1 a 3600)
                </p>
                <div className="actions">
                  <a href="/sample.csv">
                    <Download />
                    Baixar exemplo
                  </a>
                  {latest && (
                    <button
                      onClick={() =>
                        update("load", { pid: p.id, sample: true }, 2)
                      }
                    >
                      Usar exemplo sintético
                    </button>
                  )}
                </div>
              </section>
            </>
          )}
          {page === 3 && runs.length > 0 && (
            <section className="panel pad">
              <h2>Estudo de check-in · Base #{d!.id}</h2>
              <p>
                {runs.length} cenários calculados. Inclui hipóteses, comparação,
                identificação das execuções, hash de origem e resultados por
                intervalo. Abra o HTML no navegador para imprimir em PDF.
              </p>
              {downloads}
            </section>
          )}
          {page === 4 && (
            <>
              <Revisions key={p.id + "-" + d?.id} state={state} />
              <section className="panel pad">
                <h2>Versões dos dados</h2>
                {versions.map((v) => (
                  <div className="entry row between" key={v.id}>
                    #{v.id} · {v.filename} · {date(v.at)}
                    <button
                      onClick={() =>
                        update("state?pid=" + p.id + "&did=" + v.id)
                      }
                    >
                      Consultar <ArrowUpRight />
                    </button>
                  </div>
                ))}
              </section>
              <section className="panel pad">
                <h2>Eventos do projeto</h2>
                {state.history.map((h, i) => (
                  <div className="entry" key={i}>
                    {h.detail}
                    <small>{date(h.at)}</small>
                  </div>
                ))}
              </section>
            </>
          )}
          {page === 5 && <section className="panel pad">{guide}</section>}
          {page === 0 && d && (
            <footer>
              Base #{d.id} · {d.filename} · {date(d.at)} · Modelo demonstrativo
              sujeito a revisão técnica
            </footer>
          )}
        </main>
      </div>
      {modal && (
        <div
          className="overlay"
          onMouseDown={(e) => {
            if (e.target === e.currentTarget && !busy) show(null);
          }}
        >
          <section className="panel dialog" role="dialog" aria-modal="true">
            <div className="row between">
              <h2>
                {
                  {
                    project: "Novo projeto",
                    pick: "Projetos locais",
                    run: "Novo cenário",
                    load: "Importar dados",
                    report: "Exportar relatório",
                    detail: selected?.name,
                    guide: "Guia do estudo",
                  }[modal]
                }
              </h2>
              <button
                aria-label="Fechar"
                className="plain"
                onClick={() => show(null)}
              >
                <X />
              </button>
            </div>
            {modal === "pick" && (
              <>
                {state.projects.map((q) => (
                  <button
                    key={q.id}
                    className="choose"
                    onClick={() => update("state?pid=" + q.id)}
                  >
                    <FolderClosed />
                    {q.name} · {q.client}
                    {q.id === p.id && <Check />}
                  </button>
                ))}
                <button className="primary" onClick={() => show("project")}>
                  <Plus />
                  Novo projeto
                </button>
              </>
            )}
            {modal === "guide" && guide}
            {modal === "detail" && selected && (
              <>
                <p>
                  Execução #{selected.id} · {selected.status} ·{" "}
                  {selected.author} · {date(selected.at)}
                </p>
                <h3>
                  {selected.desks} balcões · {money(selected.result.cost)}
                </h3>
                <p>
                  P95 de {selected.result.p95} s · Máximo de{" "}
                  {selected.result.maximum} s · Turno de {selected.result.end} s
                </p>
                <p>
                  {selected.result.feasible
                    ? state.frontier.includes(selected.id)
                      ? "Na fronteira de Pareto."
                      : "Alternativa dominada."
                    : "Excede o limite em " + selected.result.violation + " s."}
                </p>
                {selected.assumptions.map((x) => (
                  <p key={x}>{x}</p>
                ))}
                <p>
                  {selected.model} · {selected.algorithm} · v{selected.app} ·{" "}
                  {selected.cached ? "Cache local" : "Cálculo direto"}
                </p>
                <code>{selected.key}</code>
                {state.notes
                  .filter((n) => n.run === selected.id)
                  .map((n, i) => (
                    <p key={i}>
                      {n.kind} · {n.author} · {date(n.created)}
                      <br />
                      {n.text}
                    </p>
                  ))}
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    void update(
                      "note",
                      {
                        pid: p.id,
                        did: d?.id,
                        rid: selected.id,
                        ...Object.fromEntries(new FormData(e.currentTarget)),
                      },
                      page,
                    );
                  }}
                >
                  <div className="fields">
                    <label>
                      Tipo
                      <select name="kind">
                        <option>Comentário</option>
                        <option>Decisão</option>
                        <option>Revisão solicitada</option>
                      </select>
                    </label>
                    <label>
                      Autor
                      <input required name="author" defaultValue={p.author} />
                    </label>
                  </div>
                  <label>
                    Anotação
                    <input name="text" maxLength={1000} required />
                  </label>
                  <button>Registrar anotação</button>
                </form>
                <p>
                  A verificação compara os indicadores globais com um segundo
                  cálculo.
                </p>
                {selected.status === "Calculado" && (
                  <button
                    className="primary"
                    onClick={() =>
                      update(
                        "verify",
                        { pid: p.id, did: d?.id, rid: selected.id },
                        page,
                      )
                    }
                  >
                    <CheckCheck />
                    Verificar por testes
                  </button>
                )}
                {selected.status !== "Calculado" && (
                  <ExternalDecision
                    pid={p.id}
                    run={selected}
                    save={(body) =>
                      void update(
                        "record",
                        { ...body, pid: p.id, did: d?.id, rid: selected.id },
                        page,
                      )
                    }
                  />
                )}
              </>
            )}
            {modal === "report" && (
              <>
                <p>
                  O relatório inclui todos os {runs.length} cenários da base #
                  {d?.id}, mesmo os ocultos nos filtros. O HTML pode ser aberto
                  offline e impresso em PDF.
                </p>
                {downloads}
              </>
            )}
            <form onSubmit={submit}>
              {modal === "project" && (
                <>
                  <label>
                    Projeto
                    <input name="name" maxLength={80} required />
                  </label>
                  <label>
                    Organização
                    <input name="client" required maxLength={80} />
                  </label>
                  <label>
                    Preparado por
                    <input name="author" required maxLength={80} />
                  </label>
                </>
              )}
              {modal === "run" && (
                <>
                  <p>
                    Base #{d?.id} · {d?.count} passageiros · P95 ≤ {d?.limit}{" "}
                    min
                  </p>
                  <label>
                    Modo
                    <select onChange={(e) => mode(e.target.value === "grid")}>
                      <option value="one">Cenário individual</option>
                      <option value="grid">Grade de balcões</option>
                    </select>
                  </label>
                  {!batch && (
                    <label>
                      Nome do cenário
                      <input
                        required
                        name="name"
                        maxLength={40}
                        placeholder="Ex. Reforço de equipe"
                      />
                    </label>
                  )}
                  <label>
                    {batch ? "Mínimo de balcões" : "Número de balcões"}
                    <input
                      name="desks"
                      type="number"
                      min={1}
                      max={64}
                      required
                      defaultValue={Math.min(64, (runs.at(-1)?.desks ?? 0) + 1)}
                    />
                  </label>
                  {batch && (
                    <>
                      <label>
                        Máximo de balcões
                        <input
                          name="end"
                          type="number"
                          min={1}
                          max={64}
                          required
                        />
                      </label>
                      <p>
                        Até 32 valores consecutivos. Quantidades já calculadas
                        serão mantidas.
                      </p>
                    </>
                  )}
                </>
              )}
              {modal === "load" && (
                <>
                  <p>
                    Uma nova versão preserva cálculos anteriores no histórico.
                    Use dados autorizados e identificadores fictícios.
                  </p>
                  <label>
                    Arquivo CSV, XLSX ou JSON
                    <input
                      name="file"
                      type="file"
                      accept=".csv,.xlsx,.json"
                      required
                      onChange={() => {
                        showColumns([]);
                        mapColumns(["id", "chegada_s", "atendimento_s"]);
                        changeUnit("s");
                        setArrivalMode("relative");
                        useCustomMapping(false);
                      }}
                    />
                  </label>
                  <label>
                    <input
                      type="checkbox"
                      name="custom"
                      checked={customMapping}
                      onChange={(e) => useCustomMapping(e.target.checked)}
                      style={{ width: "auto", display: "inline" }}
                    />{" "}
                    Usar mapeamento personalizado
                  </label>
                  <details>
                    <summary>Colunas e unidades de entrada</summary>
                    <p>
                      Ative a opção acima para aplicar os nomes na ordem
                      indicada. Para chegadas com data e fuso, use horários ISO
                      8601 em texto.
                    </p>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={(e) => {
                        const input = e.currentTarget.form?.elements.namedItem(
                          "file",
                        ) as HTMLInputElement | undefined;
                        void suggest(input?.files?.[0]);
                      }}
                    >
                      Sugerir mapeamento
                    </button>
                    {columns.length > 0 && (
                      <p>
                        Colunas no arquivo · {columns.join(" / ")}. Confirme as
                        sugestões antes de importar.
                      </p>
                    )}
                    {["Identificador", "Chegada", "Atendimento"].map(
                      (title, i) => (
                        <label key={title}>
                          {title}
                          <input
                            name={["identifier", "arrival", "duration"][i]}
                            value={mapping[i]}
                            maxLength={80}
                            onChange={(e) =>
                              mapColumns(
                                mapping.map((name, j) =>
                                  i === j ? e.target.value : name,
                                ),
                              )
                            }
                          />
                        </label>
                      ),
                    )}
                    <label>
                      Unidade
                      <select
                        name="unit"
                        value={inputUnit}
                        onChange={(e) => changeUnit(e.target.value)}
                      >
                        <option value="">Confirme a unidade</option>
                        <option value="s">Segundos</option>
                        <option value="min">Minutos</option>
                      </select>
                    </label>
                    {customMapping && (
                      <label>
                        Formato das chegadas
                        <select
                          value={arrivalMode}
                          onChange={(e) => setArrivalMode(e.target.value)}
                        >
                          <option value="relative">
                            Tempo relativo às 06h
                          </option>
                          <option value="iso8601">
                            Data e hora ISO 8601 com fuso
                          </option>
                        </select>
                      </label>
                    )}
                    {customMapping && arrivalMode === "iso8601" && (
                      <label>
                        Início da janela com fuso
                        <input
                          required
                          name="timeReference"
                          maxLength={25}
                          placeholder="2026-12-17T06:00:00-03:00"
                        />
                        <small>
                          A unidade selecionada vale apenas para a duração do
                          atendimento.
                        </small>
                      </label>
                    )}
                  </details>
                  <label>
                    Origem e versão
                    <input name="origin" maxLength={180} required />
                  </label>
                  <label>
                    Licença ou autorização
                    <input name="license" maxLength={120} required />
                  </label>
                  <label>
                    Limite P95 (min)
                    <input
                      name="limit"
                      type="number"
                      min={1}
                      max={240}
                      required
                      defaultValue={10}
                    />
                  </label>
                  <label>
                    Tarifa ilustrativa (R$ por balcão-hora)
                    <input
                      name="rate"
                      type="number"
                      step=".01"
                      min=".01"
                      max={100000}
                      required
                      defaultValue={50}
                    />
                  </label>
                </>
              )}
              {error && <div className="error">{error}</div>}
              {["load", "run", "project"].includes(modal) && (
                <button className="primary" disabled={busy}>
                  {modal === "run"
                    ? "Calcular"
                    : modal === "load"
                      ? "Validar e importar"
                      : "Criar projeto"}
                </button>
              )}
            </form>
          </section>
        </div>
      )}
      {busy && (
        <div className="overlay">
          <span className="panel pad">Processando…</span>
        </div>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
