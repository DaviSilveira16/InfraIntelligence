import { useState, useRef, useLayoutEffect } from "react";
import { color, fmt, type Metric, type Run } from "./model";
import { ChevronDown } from "lucide-react";

function clock(i: number) {
  return (
    String(6 + Math.floor(i / 4)).padStart(2, "0") +
    ":" +
    String((i % 4) * 15).padStart(2, "0")
  );
}
export function Chart({ runs, limit }: { runs: Run[]; limit: number }) {
  const [metric, setMetric] = useState<Metric>("p95");
  const [hidden, setHidden] = useState<number[]>([]);
  const [point, setPoint] = useState<number | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const [width, resize] = useState(800);
  useLayoutEffect(() => {
    const observer = new ResizeObserver((entries) =>
      resize(entries[0].contentRect.width),
    );
    observer.observe(box.current!);
    return () => observer.disconnect();
  }, []);
  const visible = runs.filter((r) => !hidden.includes(r.id));
  const values = visible.flatMap((r) =>
    r.result.series.map((s) => (s[metric] ?? 0) / 60),
  );
  const max = Math.max(1, ...values, metric === "p95" ? limit : 0);
  const scale = 10 ** Math.floor(Math.log10(max / 4));
  const step =
    [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]
      .map((n) => n * scale)
      .find((n) => n >= max / 5) ?? scale * 10;
  const ticks = Math.ceil(max / step);
  const top = ticks * step;
  const x = (i: number) => 36 + ((width - 62) * i) / 15;
  const y = (v: number) => 190 - (172 * v) / top;
  function line(r: Run) {
    let path = "",
      fill = "",
      start = -1;
    r.result.series.forEach((s, i) => {
      const val = s[metric];
      if (val === null) return;
      if (start < 0) start = i;
      const part = (i === start ? "M" : "L") + x(i) + "," + y(val / 60);
      path += part;
      fill += part;
      if (r.result.series[i + 1]?.[metric] == null) {
        fill += "L" + x(i) + ",190 L" + x(start) + ",190Z";
        start = -1;
      }
    });
    const c = color(runs.indexOf(r));
    return (
      <g key={r.id}>
        <defs>
          <linearGradient id={"gradient" + r.id} x2="0" y2="1">
            <stop stopColor={c} stopOpacity=".15" />
            <stop offset="1" stopColor={c} stopOpacity=".01" />
          </linearGradient>
        </defs>
        <path d={fill} fill={"url(#gradient" + r.id + ")"} />
        <path
          d={path}
          fill="none"
          stroke={c}
          strokeWidth="2.6"
          strokeLinejoin="round"
        />
        {r.result.series.map(
          (s, i) =>
            s[metric] != null && (
              <circle
                key={i}
                cx={x(i)}
                cy={y(s[metric] / 60)}
                r={point === i ? 5 : 3.1}
                fill="var(--surface)"
                stroke={c}
                strokeWidth="2"
              />
            ),
        )}
      </g>
    );
  }
  return (
    <section className="panel chart">
      <div className="row between">
        <h2>
          Tempo de espera <span className="light">(min)</span>
        </h2>
        <div className="select">
          <select
            aria-label="Indicador do gráfico"
            value={metric}
            onChange={(e) => setMetric(e.target.value as Metric)}
          >
            <option value="p95">Percentil 95</option>
            <option value="mean">Média</option>
            <option value="maximum">Máximo</option>
          </select>
          <ChevronDown size={15} />
        </div>
      </div>
      <div className="legend row">
        {runs.map((r, i) => (
          <button
            className={hidden.includes(r.id) ? "muted" : ""}
            aria-pressed={!hidden.includes(r.id)}
            key={r.id}
            onClick={() =>
              setHidden(
                hidden.includes(r.id)
                  ? hidden.filter((id) => id !== r.id)
                  : [...hidden, r.id],
              )
            }
          >
            <i style={{ background: color(i) }} />
            {r.name}
          </button>
        ))}
        {metric === "p95" && (
          <span>
            <b />
            Limite de {limit} min
          </span>
        )}
      </div>
      <div
        ref={box}
        className="plot"
        onPointerLeave={() => setPoint(null)}
        onPointerMove={(e) =>
          setPoint(
            Math.max(
              0,
              Math.min(
                15,
                Math.round(
                  ((e.clientX -
                    e.currentTarget.getBoundingClientRect().left -
                    36) *
                    15) /
                    (width - 62),
                ),
              ),
            ),
          )
        }
      >
        <svg
          width="100%"
          height="222"
          role="img"
          aria-label="Espera por intervalo de chegada de 15 minutos"
        >
          {Array.from({ length: ticks + 1 }, (_, i) => (
            <g key={i}>
              <text textAnchor="end" x="26" y={y(step * i) + 4}>
                {+(step * i).toFixed(2)}
              </text>
              <line
                x1={x(0)}
                x2={x(15)}
                y1={y(step * i)}
                y2={y(step * i)}
                stroke="var(--line)"
                strokeDasharray={i ? "4 4" : ""}
              />
            </g>
          ))}
          {Array.from(
            { length: 16 },
            (_, i) =>
              i % (width > 850 ? 1 : width > 450 ? 2 : 4) === 0 && (
                <text key={i} textAnchor="middle" x={x(i)} y={215}>
                  {clock(i)}
                </text>
              ),
          )}
          {metric === "p95" && (
            <line
              x1={x(0)}
              x2={x(15)}
              y1={y(limit)}
              y2={y(limit)}
              stroke="var(--danger)"
              strokeDasharray="6 5"
              strokeWidth="1.5"
            />
          )}
          {point !== null && (
            <line
              x1={x(point)}
              x2={x(point)}
              y1="18"
              y2="190"
              stroke="#acb8cc"
            />
          )}
          {visible.map(line)}
        </svg>
        {point !== null && (
          <div
            className="tooltip"
            style={{
              left: point > 7 ? undefined : x(point) + 6,
              right: point > 7 ? width - x(point) + 6 : undefined,
            }}
          >
            <strong>
              {clock(point)} – {clock(point + 1)} ·{" "}
              {runs[0].result.series[point].n} pax
            </strong>
            {visible.map((r) => {
              const v = r.result.series[point][metric];
              return (
                <div key={r.id}>
                  {r.name} · {v == null ? "—" : fmt(v / 60, 2) + " min"}
                </div>
              );
            })}
          </div>
        )}
      </div>
      <div className="caption">Horário de chegada · intervalos de 15 min</div>
    </section>
  );
}
