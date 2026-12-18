import { useEffect, useState } from "react";
import { api, date, type Run } from "./model";

type Evidence = {
  sid: number;
  item: number;
  page: number;
  line: number;
  title: string;
  filename: string;
  discipline: string;
  excerpt: string;
  tokens: string;
  candidate: string;
  decision: string;
  author: string | null;
  reason: string | null;
};
type Result = { rows: Evidence[]; more: boolean };
export const disciplines = [
  "Geral",
  "Aeroportos",
  "Rodovias",
  "Ferrovias",
  "Saneamento",
  "BIM e GIS",
];

export function Discipline({
  document = false,
  value = "Geral",
}: {
  document?: boolean;
  value?: string;
}) {
  return (
    <label>
      {document ? "Disciplina do documento" : "Disciplina do estudo"}
      <select name="discipline" defaultValue={value}>
        {disciplines.map((d) => (
          <option key={d}>{d}</option>
        ))}
      </select>
    </label>
  );
}

function useEvidence(
  pid: number,
  mode: string,
  term: string,
  discipline: string,
  page: number,
) {
  const [result, set] = useState<Result>();
  const [error, fail] = useState("");
  useEffect(() => {
    let live = true;
    set(undefined);
    fail("");
    const timer = setTimeout(() => {
      const qs = new URLSearchParams({
        pid: String(pid),
        mode,
        q: term,
        discipline,
        page: String(page),
      });
      api<Result>("evidence?" + qs)
        .then((data) => {
          if (live) set(data);
        })
        .catch((e) => {
          if (live) fail(String(e));
        });
    }, 150);
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [pid, mode, term, discipline, page]);
  return { result, error };
}
export function ParameterEvidence({ pid }: { pid: number }) {
  const [enabled, setEnabled] = useState(false);
  return (
    <details className="decision">
      <summary>Vincular duração a um documento</summary>
      <label>
        <input
          type="checkbox"
          checked={enabled}
          className="inline-check"
          onChange={(e) => setEnabled(e.target.checked)}
        />{" "}
        Vincular evidência aceita
      </label>
      {enabled && <DurationFields pid={pid} />}
    </details>
  );
}
function DurationFields({ pid }: { pid: number }) {
  const [term, search] = useState("");
  const [page, move] = useState(1);
  const { result, error } = useEvidence(pid, "accepted", term, "", page);
  return (
    <>
      <p>
        O valor no JSON deve corresponder a uma duração do trecho. Escolha a
        etapa e confirme que a fonte se aplica a ela.
      </p>
      <label>
        Buscar trecho aceito
        <input
          type="search"
          value={term}
          maxLength={240}
          onChange={(e) => {
            search(e.target.value);
            move(1);
          }}
        />
      </label>
      {error && <p className="error">{error}</p>}
      <label>
        Trecho que fundamenta a duração
        <select name="parameterProof" required key={page + "/" + term}>
          <option value="">Selecione um trecho aceito</option>
          {result?.rows.map((row) => (
            <option
              key={row.sid + "/" + row.item}
              value={row.sid + "/" + row.item}
            >
              {row.title} · p. {row.page}, l. {row.line} ·{" "}
              {row.excerpt.slice(0, 150)}
            </option>
          ))}
        </select>
      </label>
      <div className="actions">
        {page > 1 && (
          <button type="button" onClick={() => move(page - 1)}>
            Página anterior
          </button>
        )}
        {result?.more && (
          <button type="button" onClick={() => move(page + 1)}>
            Mais evidências
          </button>
        )}
      </div>
      <div className="fields">
        <label>
          Número da etapa após check-in
          <input
            name="proofStage"
            type="number"
            min={1}
            max={6}
            defaultValue={1}
            required
          />
        </label>
        <label>
          Duração fundamentada
          <select name="proofParameter">
            <option value="service_s">Atendimento</option>
            <option value="walking_s">Caminhada</option>
          </select>
        </label>
      </div>
      <label>
        <input
          className="inline-check"
          type="checkbox"
          name="proofConfirmed"
          required
        />{" "}
        Confirmei que a evidência fundamenta esta duração.
      </label>
    </>
  );
}
export function Matrix({
  pid,
  onOpen,
}: {
  pid: number;
  onOpen: (sid: number, item: number) => void;
}) {
  const [term, search] = useState("");
  const [discipline, choose] = useState("");
  const [mode, filter] = useState("requirements");
  const [page, move] = useState(1);
  const { result, error } = useEvidence(pid, mode, term, discipline, page);
  return (
    <section className="panel pad">
      <h2>Matriz de evidências</h2>
      <form
        className="fields"
        onSubmit={(e) => e.preventDefault()}
        onChange={() => move(1)}
      >
        <label>
          Buscar em documentos
          <input
            type="search"
            maxLength={240}
            value={term}
            onChange={(e) => search(e.target.value)}
          />
        </label>
        <label>
          Disciplina
          <select value={discipline} onChange={(e) => choose(e.target.value)}>
            <option value="">Todas</option>
            {disciplines.map((d) => (
              <option key={d}>{d}</option>
            ))}
          </select>
        </label>
        <label>
          Exibir
          <select value={mode} onChange={(e) => filter(e.target.value)}>
            <option value="requirements">Requisitos candidatos</option>
            <option value="pending">Pendências de requisitos</option>
            <option value="accepted">Evidências aceitas</option>
            <option value="all">Todos os trechos</option>
          </select>
        </label>
      </form>
      <Triage
        key={discipline}
        pid={pid}
        discipline={discipline}
        open={onOpen}
      />
      {error ? (
        <p className="error">{error}</p>
      ) : !result ? (
        <p>Consultando…</p>
      ) : result.rows.length === 0 ? (
        <p>Evidência insuficiente para os filtros escolhidos.</p>
      ) : (
        result.rows.map((row) => (
          <div className="entry" key={row.sid + "-" + row.item}>
            <div className="row between wrap">
              <strong>
                {row.title} · {row.discipline}
              </strong>
              <span className="count">{row.decision}</span>
            </div>
            <p>{row.excerpt}</p>
            <small>
              {row.filename} · página {row.page}, linha {row.line} ·{" "}
              {row.candidate} {row.tokens && " · " + row.tokens}
            </small>
            {row.author && (
              <p>
                Revisão de {row.author} — {row.reason}
              </p>
            )}
            <div className="actions evidence-actions">
              <button onClick={() => onOpen(row.sid, row.item)}>
                Revisar trecho
              </button>
              <a href={"/api/original?pid=" + pid + "&id=" + row.sid}>
                Baixar original
              </a>
            </div>
          </div>
        ))
      )}
      <div className="actions">
        {page > 1 && <button onClick={() => move(page - 1)}>Anterior</button>}
        {result?.more && (
          <button onClick={() => move(page + 1)}>Próxima página</button>
        )}
      </div>
    </section>
  );
}

type TriageResult = {
  count: number;
  comparisons: number;
  pairs: {
    score: number;
    reason: string;
    pending: Evidence;
    reference: Evidence;
  }[];
};
function Triage({
  pid,
  discipline,
  open,
}: {
  pid: number;
  discipline: string;
  open: (sid: number, item: number) => void;
}) {
  const [result, set] = useState<TriageResult>();
  const [busy, wait] = useState(false);
  const [error, fail] = useState("");
  return (
    <details className="decision">
      <summary>Triagem opcional de divergências</summary>
      <p>
        Compara pendências com evidências aceitas em{" "}
        {discipline || "todas as disciplinas"} deste projeto. Usa todos os
        trechos da disciplina, independentemente da busca. Processamento local,
        até 50 mil pares e 300 mil caracteres.
      </p>
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          const limit = Number(new FormData(e.currentTarget).get("limit"));
          set(undefined);
          fail("");
          wait(true);
          try {
            set(
              await api<TriageResult>("triage", {
                pid,
                enabled: true,
                discipline,
                limit,
              }),
            );
          } catch (e) {
            fail(String(e));
          } finally {
            wait(false);
          }
        }}
      >
        <label>
          Limite de trechos
          <input
            type="number"
            min={1}
            max={1000}
            required
            defaultValue={300}
            name="limit"
          />
        </label>
        <button disabled={busy}>
          {busy ? "Comparando…" : "Comparar trechos agora"}
        </button>
      </form>
      {error && <p className="error">{error}</p>}
      {result && (
        <p>
          {result.count} trechos · {result.comparisons} pares. Até 20 sugestões
          por semelhança textual TF-IDF a partir de 0,35. A pontuação mede
          termos em comum. Confira o contexto na fonte.
        </p>
      )}
      {result && !result.pairs.length && (
        <p>Evidência insuficiente para sugerir pares.</p>
      )}
      {result?.pairs.map((p) => (
        <div className="entry" key={p.pending.sid + "/" + p.pending.item}>
          <strong>
            {p.reason} · {p.score.toLocaleString("pt-BR")}
          </strong>
          {[p.pending, p.reference].map((r) => (
            <div key={r.sid + "/" + r.item}>
              <p>{r.excerpt}</p>
              <button onClick={() => open(r.sid, r.item)}>
                {r.decision} · {r.filename}, p. {r.page}, l. {r.line}
              </button>
            </div>
          ))}
        </div>
      ))}
    </details>
  );
}

export function ExternalDecision({
  pid,
  run,
  save,
}: {
  pid: number;
  run: Run;
  save: (body: Record<string, unknown>) => void;
}) {
  const [page, move] = useState(1);
  const { result, error } = useEvidence(pid, "accepted", "", "", page);
  const target =
    run.status === "Verificado por testes"
      ? "Revisado por engenheiro"
      : run.status === "Revisado por engenheiro"
        ? "Aprovado no processo do cliente"
        : null;
  return (
    <>
      {run.records?.map((r) => (
        <p key={r.target}>
          {r.target} · {r.signer} · {date(r.at)}
          <br />
          {r.reference} · {r.filename} · item {r.item}
        </p>
      ))}
      {target && (
        <details className="decision">
          <summary>
            {target === "Revisado por engenheiro"
              ? "Registrar revisão externa"
              : "Registrar aprovação externa"}
          </summary>
          <p>
            Registro declaratório de uma decisão já tomada fora do aplicativo.
            Confira a autoria e o documento original.
          </p>
          {error && <div className="error">{error}</div>}
          {result?.rows.length ? (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const form = Object.fromEntries(new FormData(e.currentTarget));
                const [sid, item] = String(form.proof).split("/").map(Number);
                save({
                  sid,
                  item,
                  signer: form.signer,
                  reference: form.reference,
                  confirmed: form.confirmed === "on",
                  target,
                });
              }}
            >
              <label>
                Responsável pela decisão
                <input required name="signer" maxLength={80} />
              </label>
              <label>
                Registro ou protocolo externo
                <input required name="reference" maxLength={200} />
              </label>
              <label>
                Evidência aceita
                <select name="proof" key={page} required>
                  <option value="">Selecione um trecho</option>
                  {result.rows.map((r) => (
                    <option
                      key={r.sid + "/" + r.item}
                      value={r.sid + "/" + r.item}
                    >
                      {r.title} · p. {r.page} · {r.excerpt.slice(0, 100)}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <input
                  type="checkbox"
                  required
                  name="confirmed"
                  className="inline-check"
                />{" "}
                Confirmo que o documento comprova a decisão externa desta
                execução.
              </label>
              <button>Registrar decisão externa</button>
            </form>
          ) : (
            <p>
              Importe um documento em Estudos e modelos e registre o aceite da
              evidência para continuar.
            </p>
          )}
          <div className="actions">
            {page > 1 && (
              <button onClick={() => move(page - 1)}>Anterior</button>
            )}
            {result?.more && (
              <button onClick={() => move(page + 1)}>Mais evidências</button>
            )}
          </div>
        </details>
      )}
    </>
  );
}
