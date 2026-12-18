import { useId, useState } from "react";
import { fmt } from "./model";

export type RouteAlignment = {
  name: string;
  profile: { station: number; design: number; ground: number | null }[];
};

export default function RouteProfile({
  alignments,
}: {
  alignments: RouteAlignment[];
}) {
  const [index, select] = useState(0);
  const title = useId();
  const alignment = alignments[index] ?? alignments[0];
  const profile = alignment.profile;
  const levels = profile.flatMap((point) =>
    point.ground == null ? [point.design] : [point.design, point.ground],
  );
  const lo = Math.floor(Math.min(...levels));
  const hi = Math.max(lo + 1, Math.ceil(Math.max(...levels)));
  const max = profile.at(-1)!.station;
  const x = (station: number) => 76 + (station * 624) / max;
  const y = (height: number) => 224 - ((height - lo) * 183) / (hi - lo);
  const line = (field: "design" | "ground") =>
    profile.map((p) => x(p.station) + "," + y(p[field] ?? p.design)).join(" ");
  const terrain = profile.some((p) => p.ground !== null);
  return (
    <section className="route-profile">
      <div className="row between wrap">
        <h3>Perfil longitudinal</h3>
        <label>
          Traçado exibido{" "}
          <select value={index} onChange={(e) => select(+e.target.value)}>
            {alignments.map((a, i) => (
              <option key={a.name} value={i}>
                {a.name}
              </option>
            ))}
          </select>
        </label>
      </div>
      <svg
        className="map"
        viewBox="0 0 750 274"
        role="img"
        aria-labelledby={title}
      >
        <title id={title}>Elevação ao longo do traçado {alignment.name}</title>
        {[0, 0.25, 0.5, 0.75, 1].map((part) => {
          const level = lo + part * (hi - lo);
          return (
            <g key={part}>
              <line
                x1={76}
                x2={700}
                y1={y(level)}
                y2={y(level)}
                stroke="var(--line)"
              />
              <text x={64} y={y(level) + 5} textAnchor="end">
                {fmt(level, 1)}
              </text>
              <text x={x(max * part)} y={248} textAnchor="middle">
                {fmt(max * part, 0)}
              </text>
            </g>
          );
        })}
        <text x={20} y={22}>
          Cota (m)
        </text>
        <text x={388} y={268} textAnchor="middle">
          Distância horizontal acumulada (m)
        </text>
        {terrain && (
          <polyline
            points={line("ground")}
            stroke="var(--series3)"
            strokeDasharray="7 4"
            strokeWidth="3"
            fill="none"
          />
        )}
        <polyline
          points={line("design")}
          stroke="var(--series1)"
          strokeWidth="3"
          fill="none"
        />
      </svg>
      <p>
        Eixo em verde{terrain ? " e terreno em laranja tracejado" : ""}. As
        escalas horizontal e vertical são independentes.
      </p>
    </section>
  );
}
