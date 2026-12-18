export type Base = {
  id: number;
  filename: string;
  count: number;
  limit: number;
  rate: number;
  origin: string;
  license: string;
  synthetic: boolean;
  at: string;
  sha256: string;
  warnings: string[];
  time_anchor?: { original: string; utc: string };
};
export type Metric = "mean" | "p95" | "maximum";
export type Run = {
  records?: {
    target: string;
    signer: string;
    reference: string;
    filename: string;
    at: string;
    item: number;
  }[];
  id: number;
  desks: number;
  name: string;
  model: string;
  algorithm: string;
  key: string;
  at: string;
  author: string;
  status: string;
  app: string;
  cached: boolean;
  assumptions: string[];
  result: Record<Metric, number> & {
    series: (Record<Metric, number | null> & { n: number })[];
    cost: number;
    utilization: number;
    feasible: boolean;
    violation: number;
    end: number;
  };
};
type Project = { id: number; name: string; client: string; author: string };
export type State = {
  notes: {
    run: number;
    author: string;
    kind: string;
    text: string;
    created: string;
  }[];
  project: Project;
  projects: Project[];
  dataset: Base | null;
  versions: Base[];
  history: { at: string; detail: string }[];
  runs: Run[];
  best: number | null;
  frontier: number[];
};
export const fmt = (x: number, d = 1) =>
  x.toLocaleString("pt-BR", {
    minimumFractionDigits: d,
    maximumFractionDigits: d,
  });
export const money = (x: number) => "R$ " + fmt(x / 100, 2);
export const date = (x: string) => new Date(x).toLocaleString("pt-BR");
export const color = (i: number) =>
  [
    "var(--series1)",
    "var(--series2)",
    "var(--series3)",
    "var(--series4)",
    "var(--series5)",
  ][i] ?? `hsl(${(i * 137) % 360},62%,42%)`;
export async function api<T = State>(
  route: string,
  body?: unknown,
): Promise<T> {
  const response = await fetch(
    "/api/" + route,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  const data = await response.json();
  if (!response.ok)
    throw new Error([data.error, ...(data.issues || [])].join("\n"));
  return data;
}
