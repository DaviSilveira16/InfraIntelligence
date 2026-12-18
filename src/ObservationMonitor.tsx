import { useEffect, useState, type FormEvent } from "react";
import { api, date, type State } from "./model";

type Monitor = {
  scenario: string;
  rows: { captured: string; passengers: number; p95_seconds: number }[];
  status: string;
  age_seconds: number | null;
  stale_seconds: number;
};

export default function ObservationMonitor({ state }: { state: State }) {
  const [id, select] = useState(state.runs[0]?.id ?? 0);
  const [report, setReport] = useState<Monitor>();
  const [error, fail] = useState("");
  const [busy, wait] = useState(false);
  const [edit, refresh] = useState(0);
  const [active, toggle] = useState(false);
  const pid = state.project.id,
    did = state.dataset?.id;
  const run = state.runs.find((r) => r.id === id) ?? state.runs[0];
  const rid = run?.id;
  useEffect(() => {
    if (!active || !did || !rid) return;
    let valid = true;
    let timer: number;
    setReport(undefined);
    const update = async () => {
      try {
        const result = await api<Monitor>(
          "observations?pid=" + pid + "&did=" + did + "&rid=" + rid,
        );
        if (valid) {
          setReport(result);
          fail("");
        }
      } catch (e) {
        if (valid) fail(String(e));
      }
      if (valid) timer = window.setTimeout(update, 4000);
    };
    void update();
    return () => {
      valid = false;
      clearTimeout(timer);
    };
  }, [pid, did, rid, edit, active]);
  async function publish(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fields = new FormData(e.currentTarget);
    wait(true);
    fail("");
    try {
      await api("observation", {
        pid,
        did,
        rid,
        synthetic: true,
        passengers: Number(fields.get("passengers")),
        p95_seconds: Number(fields.get("p95")),
      });
      refresh((value) => value + 1);
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  if (!run) return null;
  return (
    <section className="panel pad">
      <div className="row between wrap">
        <h2>Monitor de leituras sintéticas</h2>
        <button onClick={() => toggle(!active)}>
          {active ? "Recolher monitor" : "Abrir monitor"}
        </button>
      </div>
      {active && (
        <>
          <p>
            Ensaio local de atualização de observações. A janela de interesse é
            de {report?.stale_seconds ?? 180} segundos.
          </p>
          <label>
            Cenário do monitor
            <select value={rid} onChange={(e) => select(+e.target.value)}>
              {state.runs.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>
          <form onSubmit={publish} key={rid}>
            <div className="fields">
              <label>
                Passageiros da leitura sintética
                <input
                  name="passengers"
                  type="number"
                  required
                  min={1}
                  max={10000}
                  defaultValue={state.dataset?.count ?? 1}
                />
              </label>
              <label>
                P95 sintético (s)
                <input
                  name="p95"
                  type="number"
                  required
                  min={0}
                  max={86400}
                  defaultValue={run.result.p95}
                />
              </label>
            </div>
            <button disabled={busy}>Publicar leitura sintética</button>
          </form>
          {error && <p className="error">{error}</p>}
          {report && (
            <>
              <p role="status">
                {report.status}
                {report.age_seconds !== null &&
                  " · Última leitura há " + report.age_seconds + " s"}
              </p>
              {!!report.rows.length && (
                <div className="scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Hora da leitura</th>
                        <th>Passageiros</th>
                        <th>P95 sintético (s)</th>
                        <th>Diferença do cenário (s)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {report.rows.map((row) => (
                        <tr key={row.captured}>
                          <td>{date(row.captured)}</td>
                          <td>{row.passengers}</td>
                          <td>{row.p95_seconds}</td>
                          <td>{row.p95_seconds - run.result.p95}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
        </>
      )}
    </section>
  );
}
