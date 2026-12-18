import { useState } from "react";

type Point = [number, number];
type Movement = {
  flight: string;
  arrival: string[];
  departure: string[];
  reservations: { resource: string; start: number; end: number }[];
};
export type ApronResult = {
  nodes: Record<string, Point>;
  links: [string, string][];
  movements: Movement[];
};

export default function ApronPlan({ result }: { result: ApronResult }) {
  const [flight, select] = useState("");
  const move =
    result.movements.find((row) => row.flight === flight) ??
    result.movements[0];
  const entries = Object.entries(result.nodes);
  const left = Math.min(...entries.map(([, p]) => p[0]));
  const top = Math.max(...entries.map(([, p]) => p[1]));
  const width = Math.max(1, ...entries.map(([, p]) => p[0] - left));
  const height = Math.max(1, ...entries.map(([, p]) => top - p[1]));
  const scale = Math.min(620 / width, 200 / height);
  const px = (name: string) =>
    (720 - width * scale) / 2 + (result.nodes[name][0] - left) * scale;
  const py = (name: string) =>
    (278 - height * scale) / 2 + (top - result.nodes[name][1]) * scale;
  const trace = (path: string[]) =>
    path.map((name) => px(name) + "," + py(name)).join(" ");
  const reservations = result.movements.flatMap((row) => row.reservations);
  const from = Math.min(...reservations.map((r) => r.start));
  const to = Math.max(...reservations.map((r) => r.end));
  return (
    <section className="apron-plan">
      <div className="row between wrap">
        <h3>Plano de circulação</h3>
        <label className="apron-select">
          Voo para inspecionar
          <select
            value={move.flight}
            onChange={(event) => select(event.target.value)}
          >
            {result.movements.map((row) => (
              <option key={row.flight}>{row.flight}</option>
            ))}
          </select>
        </label>
      </div>
      <svg
        className="map"
        viewBox="0 0 720 278"
        role="img"
        aria-label="Malha de pátio com percurso de chegada e saída"
      >
        {result.links.map(([a, b]) => (
          <line
            key={a + "\u001f" + b}
            x1={px(a)}
            y1={py(a)}
            x2={px(b)}
            y2={py(b)}
            stroke="var(--line)"
            strokeWidth="12"
            strokeLinecap="round"
          />
        ))}
        <polyline
          points={trace(move.arrival)}
          stroke="var(--series1)"
          strokeWidth="8"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
        <polyline
          points={trace(move.departure)}
          stroke="var(--series3)"
          strokeDasharray="9 5"
          strokeWidth="4"
          strokeLinejoin="round"
          fill="none"
        />
        {entries.map(([name]) => (
          <g key={name}>
            <circle
              cx={px(name)}
              cy={py(name)}
              r="5"
              fill="var(--surface)"
              stroke="var(--ink)"
              strokeWidth="1.5"
            />
            <text
              x={px(name)}
              y={py(name) - 13}
              textAnchor={
                px(name) < 110 ? "start" : px(name) > 610 ? "end" : "middle"
              }
              fill="var(--ink)"
            >
              {name.length > 22 ? name.slice(0, 21) + "…" : name}
              <title>{name}</title>
            </text>
          </g>
        ))}
      </svg>
      <div className="apron-paths">
        <p>
          <span className="apron-legend in" /> <strong>Chegada</strong>{" "}
          {move.arrival.join(" → ")}
        </p>
        <p>
          <span className="apron-legend out" /> <strong>Saída</strong>{" "}
          {move.departure.join(" → ")}
        </p>
      </div>
      <h3>Reservas do voo {move.flight}</h3>
      <p className="secondary">
        Escala de {from} a {to} s para todos os voos. Os horários de liberação
        incluem as folgas informadas.
      </p>
      <div className="apron-timeline">
        {move.reservations.map((reserve, i) => (
          <div key={i} className="apron-slot">
            <span>{reserve.resource}</span>
            <div className="track" aria-hidden="true">
              <i
                style={{
                  left: ((reserve.start - from) * 100) / (to - from) + "%",
                  width:
                    ((reserve.end - reserve.start) * 100) / (to - from) + "%",
                }}
              />
            </div>
            <span>
              {reserve.start}–{reserve.end} s
            </span>
          </div>
        ))}
      </div>
    </section>
  );
}
