import {
  lazy,
  Suspense,
  useEffect,
  useMemo,
  useState,
  type FormEvent,
} from "react";
import { api, color, date, type State } from "./model";
import type { MeshData } from "./Spatial";
import type { ApronResult } from "./ApronPlan";
import type { RouteAlignment } from "./RouteProfile";
import roadExample from "../examples/tracados-sinteticos.json";
import waterExample from "../examples/rede-hidraulica-sintetica.json";
import railExample from "../examples/grade-ferroviaria-sintetica.json";
import pilotExample from "../examples/ensaio-pareado-sintetico.json";
import apronExample from "../examples/patio-sintetico.json";
import { Discipline, Matrix, ParameterEvidence, disciplines } from "./Evidence";
import { changedFields, compareSpatial, type Row } from "./revisions";
import {
  CheckinFields,
  checkinParams,
  OptimizationView,
  type Optimization,
} from "./CheckinOptimization";
import { EconomicFields } from "./EconomicStudy";
import { RuleFields, ruleParams } from "./RuleFields";
const Spatial = lazy(() => import("./Spatial"));
const ApronPlan = lazy(() => import("./ApronPlan"));
const RouteProfile = lazy(() => import("./RouteProfile"));
const kinds = {
  assistant: [
    "Assistente técnico com evidências",
    "Consulte os documentos do projeto, recupere trechos citados e explique os indicadores de um estudo computacional registrado.",
  ],
  rules: [
    "Validação automática por regras",
    "Verifique dados e indicadores com regras versionadas, severidades, unidades, evidências e acompanhamento de correções.",
  ],
  checkin_optimization: [
    "Otimização de recursos de check-in",
    "Formule o dimensionamento de balcões, escolha o objetivo e restrições, execute a enumeração e consulte a fronteira de Pareto.",
  ],
  economics: [
    "Engenharia de custos e fluxo de caixa",
    "Compare os investimentos vinculados à otimização de check-in com VPL, TIR, payback, custo de ciclo de vida, risco e sensibilidade.",
  ],
  qualification: [
    "Conferência sintética de resultados",
    "Compare indicadores de estudos deste projeto com valores de referência e tolerâncias declaradas. Cada critério guarda a origem. O resultado fica disponível para revisão humana.",
  ],
  pilot: [
    "Ensaio pareado sintético",
    "Reproduza o protocolo de comparação com duas ordens de aplicação e tempos fictícios de preparação, comparação, revisão e retrabalho.",
  ],
  terminal_validation: [
    "Validação do terminal",
    "Vincule as observações à base de passageiros pelo ID e horário de chegada. Use uma coorte posterior para medir o erro da espera após ajustar serviço e caminhada.",
  ],
  terminal: [
    "Fluxo no terminal",
    "Use a base de passageiros selecionada. Defina balcões de check-in e, em cada etapa seguinte, postos de atendimento, serviço e caminhada em segundos. A meta da base será aplicada à espera total.",
  ],
  indicator: [
    "Indicador personalizado",
    "Divida cost, p95, mean, maximum ou end por passengers, desks ou one. Defina o nome e a meta máxima.",
  ],
  benchmark: [
    "Comparar projetos",
    "Informe o ID de outro projeto com a mesma base, tarifa, meta e modelo. Apenas equipes em comum entram no cálculo.",
  ],
  route: [
    "Traçados de transporte",
    "Compare eixos 3D com limites declarados de rampa, raio indicativo, tempo, CAPEX e volume/capacidade. Inclua terreno e custos para estimar volumes e custo presente.",
  ],
  calibration: [
    "Calibração de previsões",
    "Séries pareadas em segundos. Separe os primeiros pares para estimar o fator multiplicativo e reserve os demais para validação.",
  ],
  staff: [
    "Escala de atendimento",
    "Períodos iguais. Chegadas em passageiros, custo por balcão por período em reais, capacidade por balcão por período em passageiros. Fila final zero. Penalidade em R$ por passageiro pendente por período.",
  ],
  road: [
    "Rodovias e mobilidade",
    "Demanda em veículos/h. Capacidade por faixa em veículos/h × faixas. Custo em R$. Fluxo estacionário, sem interseções.",
  ],
  rail: [
    "Ferrovias",
    "Demanda em trens/h. Vias independentes × 3.600 / intervalo em segundos. Sem cruzamentos ou paradas. Custo em R$.",
  ],
  water: [
    "Saneamento",
    "Demanda em L/s. Diâmetro interno em mm e velocidade em m/s. Vazão por área × velocidade em seção cheia. Custo em R$. Sem perdas de carga.",
  ],
  apron: [
    "Posições de aeronaves",
    "Início, fim e intervalo de liberação em minutos. Envergadura e largura útil em metros. Custos em R$ por uso. Alocação inteira sem análise das trajetórias.",
  ],
  apron_flow: [
    "Circulação no pátio",
    "Compare posições, trajetos e atrasos discretos em uma malha de pátio. Use coordenadas locais em metros e tempos em segundos desde o início do estudo.",
  ],
  rail_timetable: [
    "Grades ferroviárias",
    "Compare horários, ocupação dos trechos, paradas e conflitos em plataformas. Os tempos de percurso e liberação são declarados no estudo.",
  ],
  hydraulics: [
    "Pressão em rede ramificada",
    "Compare diâmetros sob diferentes demandas. Informe as cotas, a carga na fonte, a pressão mínima, o fator de atrito e o limite de velocidade.",
  ],
  metrics: [
    "Erros de previsão",
    "Pares observados e previstos em segundos, na mesma ordem.",
  ],
  external: [
    "Resultado externo",
    "Compare o P95 de um cenário por JSON ou várias métricas da base em CSV infra-metrics/1. Use uma exportação autorizada e confira a definição de espera.",
  ],
  document: [
    "Documentos",
    "Texto, Markdown ou PDF com texto. Os candidatos a requisito ficam vinculados ao trecho e à página.",
  ],
  geo: ["Geografia", "GeoJSON em WGS84 com pontos, linhas e polígonos."],
  ifc: [
    "Modelo IFC",
    "Envie um recorte IFC em STEP. Opcionalmente inclua os requisitos IDS.",
  ],
};
const templates = {
  qualification: {
    synthetic: true,
    criteria: [
      {
        study: 1,
        row: 1,
        field: "Comprimento (m)",
        expected: 1000,
        tolerance: 1,
        reference: "Cálculo manual sintético, registrar fórmula e origem",
      },
    ],
  },
  pilot: pilotExample,
  apron_flow: apronExample,
  hydraulics: waterExample,
  rail_timetable: railExample,
  terminal_validation: {
    desks: 7,
    stages: [{ name: "Inspeção", counters: 1, service_s: 55, walking_s: 90 }],
    mae_tolerance_s: 5,
  },
  terminal: {
    desks: 7,
    stages: [
      { name: "Inspeção", counters: 4, service_s: 55, walking_s: 90 },
      { name: "Embarque", counters: 2, service_s: 20, walking_s: 180 },
    ],
  },
  indicator: {
    name: "Custo unitário",
    numerator: "cost",
    denominator: "passengers",
    threshold: 2.3,
  },
  benchmark: { project: 2 },
  route: roadExample,
  calibration: {
    observed: [120, 60, 90, 108, 180],
    predicted: [100, 50, 80, 90, 150],
    train: 3,
  },
  staff: {
    arrivals: [15, 40, 22, 10],
    rates: [80, 70, 75, 90],
    maximum: 5,
    capacity: 10,
    queueLimit: 30,
    penalty: 2,
    seed: 427,
    budget: 60,
    scenarios: [
      [20, 48, 26, 12],
      [30, 37, 25, 15],
    ],
  },
  road: {
    demand: 2600,
    options: [
      { lanes: 1, perLane: 1500, cost: 300000 },
      { lanes: 2, perLane: 1500, cost: 550000 },
    ],
  },
  rail: {
    demand: 15,
    options: [
      { tracks: 1, headway: 300, cost: 800000 },
      { tracks: 2, headway: 360, cost: 1450000 },
    ],
  },
  water: {
    demand: 50,
    options: [
      { diameter: 200, speed: 1, cost: 100000 },
      { diameter: 300, speed: 1, cost: 160000 },
    ],
  },
  apron: {
    buffer: 5,
    flights: [
      { id: "V1", start: 10, end: 90, span: 32 },
      { id: "V2", start: 65, end: 110, span: 38 },
    ],
    stands: [
      { id: "A", width: 35, cost: 210 },
      { id: "B", width: 40, cost: 340 },
    ],
  },
  metrics: { observed: [120, 0, 90], predicted: [100, 5, 90] },
};
const networkExamples = {
  road: {
    demand: 1800,
    segments: [
      { lanes: 2, perLane: 1500, cost: 550000 },
      { lanes: 1, perLane: 1500, cost: 300000 },
    ],
  },
  rail: {
    demand: 15,
    segments: [
      { tracks: 2, headway: 360, cost: 1450000 },
      { tracks: 1, headway: 300, cost: 800000 },
    ],
  },
  water: {
    demand: 50,
    segments: [
      { diameter: 300, speed: 1, cost: 160000 },
      { diameter: 200, speed: 1, cost: 100000 },
    ],
  },
};
type NetworkMode = "alternatives" | "network" | "expansion";
function networkTemplate(
  kind: keyof typeof networkExamples,
  expansion: boolean,
) {
  const { demand, segments } = networkExamples[kind];
  const upgrades = {
    road: [{ lanes: 2 }, { lanes: 3 }],
    rail: [{ tracks: 2 }, { tracks: 3 }],
    water: [{ diameter: 300 }, { diameter: 350 }],
  }[kind];
  return {
    from: "Origem",
    to: "Destino",
    demand,
    profile: [
      { minutes: 15, demand },
      { minutes: 30, demand: demand * 0.6 },
    ],
    links: segments.map((segment, i) => ({
      ...segment,
      from: i ? "Junção" : "Origem",
      to: i ? "Destino" : "Junção",
    })),
    ...(expansion
      ? {
          budget: 220000,
          upgrades: upgrades.map((upgrade, i) => ({
            name: "Reforço " + (i + 1),
            from: "Junção",
            to: "Destino",
            cost: (i + 1) * 100000,
            upgrade,
          })),
        }
      : {}),
  };
}
type Kind = keyof typeof kinds;
const connectorProfiles = {
  aviplan: "AviPLAN",
  arcport: "ArcPORT Terminal Module",
  airtop: "AirTOP",
  anylogic: "AnyLogic",
  arena: "Arena",
  flexsim: "FlexSim",
  "plant-simulation": "Plant Simulation",
  cast: "CAST",
};
const defaultDiscipline: Partial<Record<Kind, string>> = {
  checkin_optimization: "Aeroportos",
  economics: "Aeroportos",
  terminal: "Aeroportos",
  terminal_validation: "Aeroportos",
  staff: "Aeroportos",
  apron: "Aeroportos",
  apron_flow: "Aeroportos",
  external: "Aeroportos",
  road: "Rodovias",
  route: "Rodovias",
  rail: "Ferrovias",
  rail_timetable: "Ferrovias",
  water: "Saneamento",
  hydraulics: "Saneamento",
  ifc: "BIM e GIS",
  geo: "BIM e GIS",
};
type Summary = {
  id: number;
  title: string;
  kind: Kind;
  created: string;
  discipline: string;
  target_dataset_id?: number;
};
type Entry = Summary & {
  params?: {
    dataset?: { id: number; sha256: string; synthetic: boolean };
    optimization?: { id: number; sha256: string; result_sha256: string };
    target?: { id: number; kind: string; sha256: string; rows_sha256: string };
    previous_validation?: { id: number; sha256: string };
    validation?: {
      id: number;
      sha256: string;
      divergences: number;
      human_review: number;
    };
    sources?: {
      sid: number;
      item: number;
      filename: string;
      page: number;
      line: number;
      sha256: string;
    }[];
    calculation?: { id: number; title: string; result_sha256: string } | null;
  };
  parameter_evidence?: {
    sid: number;
    item: number;
    filename: string;
    stage_name: string;
    seconds: number;
    parameter: string;
    checked_by: string;
    confirmed_by: string;
    excerpt: { Página: number; Linha: number };
  };
  filename: string;
  source: string;
  sha256: string;
  result: {
    message: string;
    rows: Row[];
    checks?: Row[];
    profile?: { rows: Row[]; message: string };
    apron?: ApronResult;
    alignments?: RouteAlignment[];
    sensitivity?: Row[];
    details?: { title: string; message: string; rows: Row[] };
    sections?: { title: string; message: string; rows: Row[] }[];
    optimization?: Optimization;
    features?: Geometry[];
    meshes?: MeshData[];
  };
  findings: {
    item: number;
    author: string;
    decision: string;
    reason: string;
  }[];
};
type Point = [number, number];
type Geometry = { type: string; coordinates: Point | Point[] | Point[][] };
type Diff = {
  metadata: FieldDiff[];
  params: FieldDiff[];
  truncated: boolean;
  document?: {
    inserted: number;
    removed: number;
    replaced_old: number;
    replaced_new: number;
    blocks: number;
  } | null;
  blocks: {
    tag: "insert" | "delete" | "replace";
    previous: Ref[];
    current: Ref[];
    before_count: number;
    after_count: number;
  }[];
};
type Ref = { item: number; page: number; line: number; excerpt: string };
type FieldDiff = {
  field: string;
  previous: string | number | boolean | null;
  current: string | number | boolean | null;
  summary_only: boolean;
};
function MapView({
  features,
  rows,
  route,
  previous,
}: {
  features: Geometry[];
  rows: Row[];
  route: boolean;
  previous?: Geometry[];
}) {
  function paths(items: Geometry[]) {
    return items.flatMap((f) =>
      f.type === "Point"
        ? [[f.coordinates as Point]]
        : f.type === "LineString"
          ? [f.coordinates as Point[]]
          : (f.coordinates as Point[][]),
    );
  }
  const lines = paths(features);
  const priorLines = paths(previous ?? []);
  const pts = [...priorLines, ...lines].flat();
  const west = pts.reduce((v, p) => Math.min(v, p[0]), Infinity),
    north = pts.reduce((v, p) => Math.max(v, p[1]), -Infinity);
  const width = pts.reduce((v, p) => Math.max(v, p[0] - west), 1e-8);
  const height = pts.reduce((v, p) => Math.max(v, north - p[1]), 1e-8);
  const scale = Math.min(720 / width, 280 / height);
  const x = (p: Point) => (800 - width * scale) / 2 + (p[0] - west) * scale,
    y = (p: Point) => (340 - height * scale) / 2 + (north - p[1]) * scale;
  return (
    <svg
      className={route ? "map route-map" : "map"}
      width="100%"
      viewBox="0 0 800 340"
      aria-label={route ? "Plano local em metros" : "Camada em graus"}
    >
      <title>
        {route ? "Plano local em metros" : "Longitude e latitude em graus"}
      </title>
      {[...priorLines, ...lines].map((line, i) =>
        line.length === 1 ? (
          <circle
            key={i}
            cx={x(line[0])}
            cy={y(line[0])}
            fill={i < priorLines.length ? "none" : "var(--series1)"}
            stroke={i < priorLines.length ? "var(--series3)" : undefined}
            strokeWidth="2"
            r={i < priorLines.length ? 9 : 6}
          />
        ) : (
          <polyline
            key={i}
            points={line.map((p) => x(p) + "," + y(p)).join(" ")}
            stroke={
              i < priorLines.length
                ? "var(--series3)"
                : route
                  ? color(i)
                  : "var(--series1)"
            }
            strokeDasharray={
              i < priorLines.length ||
              (route && rows[i]?.["Situação"] === "Inviável")
                ? "6 4"
                : undefined
            }
            strokeWidth="2"
            fill="none"
          />
        ),
      )}
      {features.map((feature, i) => {
        const r = rows[i];
        const path = feature.coordinates as Point[];
        const point = route
          ? (path[Math.floor((path.length - 1) / 2)].map((v, j) =>
              path.length === 2 ? (v + path[1][j]) / 2 : v,
            ) as Point)
          : ([Number(r.Longitude), Number(r.Latitude)] as Point);
        return route || r["P95 (s)"] != null ? (
          <text
            key={i}
            x={x(point)}
            y={y(point) - 9}
            textAnchor={x(point) > 620 ? "end" : "start"}
            style={{ fontSize: 15, fill: "var(--ink)", fontWeight: 650 }}
          >
            {route ? cell(r.Traçado) : "P95 " + cell(r["P95 (s)"]) + " s"}
          </text>
        ) : null;
      })}
    </svg>
  );
}
function spatialDifference(prior?: Entry, current?: Entry) {
  if (!prior || !current) return;
  if (current.kind === "geo") {
    const layer = (entry: Entry) =>
      entry.result.rows.map((row, i) => ({
        row,
        path: entry.result.features?.[i],
      }));
    return compareSpatial(
      layer(prior),
      layer(current),
      ({ row }) =>
        row.ID != null
          ? "id:" + row.ID
          : row.Elemento && !/^\d+$/.test(String(row.Elemento))
            ? "name:" + row.Elemento
            : "",
      ({ row }) => String(row.Elemento),
      (a, b) =>
        [
          ...(JSON.stringify(a.path) !== JSON.stringify(b.path)
            ? ["Coordenadas"]
            : []),
          ...changedFields(a.row, b.row, [
            "Elemento",
            "P95 (s)",
            "Balcões",
            "Área (m²)",
            "Extensão ou perímetro externo (m)",
          ]),
        ].join(" · "),
    );
  }
  if (current.kind === "ifc") {
    const layer = (entry: Entry) => {
      const meshes = new Map(
        entry.result.meshes?.map((mesh) => [mesh.name, mesh]),
      );
      return entry.result.rows.map((row) => ({
        row,
        mesh: meshes.get(String(row.GUID)),
      }));
    };
    return compareSpatial(
      layer(prior),
      layer(current),
      ({ row }) => (row.GUID ? String(row.GUID) : ""),
      ({ row }) => String(row.Nome) + " · " + row.GUID,
      (a, b) =>
        [
          ...(JSON.stringify([a.mesh?.vertices, a.mesh?.indices]) !==
          JSON.stringify([b.mesh?.vertices, b.mesh?.indices])
            ? ["Malha ou ordem dos vértices"]
            : []),
          ...changedFields(a.row, b.row, [
            "Nome",
            "Tipo",
            "Contêiner",
            "Propriedades",
            "Malha",
            "P95 (s)",
            "Balcões",
          ]),
        ].join(" · "),
    );
  }
}
function RevisionDetails({ details }: { details: Diff }) {
  const fields = [...details.metadata, ...details.params];
  return (
    <>
      <h3>Origem e parâmetros</h3>
      {fields.length > 0 ? (
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Campo</th>
                <th>Anterior</th>
                <th>Atual</th>
              </tr>
            </thead>
            <tbody>
              {fields.map((change) => (
                <tr key={change.field}>
                  <th scope="row">{change.field}</th>
                  <td>{cell(change.previous)}</td>
                  <td>
                    {cell(change.current)}
                    {change.summary_only && " · conteúdo alterado"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p>Origem e parâmetros sem alterações registradas.</p>
      )}
      {details.truncated && (
        <p>
          São exibidos até 60 campos de cada grupo. Consulte os dois dossiês
          para os valores completos.
        </p>
      )}
      {details.document && (
        <>
          <h3>Alinhamento por conteúdo</h3>
          <p>
            {details.document.inserted} linhas inseridas ·{" "}
            {details.document.removed} removidas ·{" "}
            {details.document.replaced_new} linhas atuais em substituições.
            Espaços e mudanças de paginação não criam diferenças isoladamente.
          </p>
          {details.blocks.map((block, i) => (
            <section className="entry revision-entry" key={i}>
              <h4>
                {block.tag === "insert"
                  ? "Inserção"
                  : block.tag === "delete"
                    ? "Remoção"
                    : "Substituição"}
              </h4>
              <div className="fields">
                {(
                  [
                    ["Revisão anterior", block.previous, block.before_count],
                    ["Revisão atual", block.current, block.after_count],
                  ] as const
                ).map(([label, items, count]) => (
                  <div key={label}>
                    <strong>{label}</strong>
                    {!items.length && <p>—</p>}
                    {items.map((item) => (
                      <p key={item.item}>
                        <small>
                          p. {item.page}, l. {item.line}
                        </small>
                        <br />
                        {item.excerpt}
                      </p>
                    ))}
                    {count > items.length && (
                      <small>
                        Mais {count - items.length} linhas no original.
                      </small>
                    )}
                  </div>
                ))}
              </div>
            </section>
          ))}
          {details.document.blocks > details.blocks.length && (
            <p>
              São exibidos os primeiros {details.blocks.length} blocos de{" "}
              {details.document.blocks}.
            </p>
          )}
        </>
      )}
    </>
  );
}
function fileData(file: File) {
  if (file.size > 2000000) throw Error("Use arquivos de até 2 MB.");
  return new Promise<string>((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result).split(",")[1]);
    r.onerror = () => reject(Error("Falha de leitura"));
    r.readAsDataURL(file);
  });
}
function cell(x: Row[string]) {
  return typeof x === "boolean"
    ? x
      ? "Sim"
      : "Não"
    : x == null
      ? "—"
      : typeof x === "number"
        ? x.toLocaleString("pt-BR", { maximumFractionDigits: 9 })
        : x;
}
export function Studies({ state }: { state: State }) {
  const pid = state.project.id;
  const [kind, choose] = useState<Kind>("road");
  const [externalProfile, chooseProfile] = useState("");
  const [disciplineFilter, filterDiscipline] = useState("");
  const [network, setNetwork] = useState<NetworkMode>("alternatives");
  const [items, list] = useState<Summary[]>([]);
  const [entry, display] = useState<Entry>();
  const [error, fail] = useState("");
  const [busy, wait] = useState(false);
  const [term, search] = useState("");
  const [item, focus] = useState(0);
  const [expanded, edit] = useState(true);
  const [prior, compare] = useState<Entry>();
  const [details, showDetails] = useState<Diff>();
  const revision = useMemo(
    () => spatialDifference(prior, entry),
    [prior, entry],
  );
  const url = "studies?pid=" + pid;
  const previousId = prior?.id,
    currentId = entry?.id;
  useEffect(() => {
    let active = true;
    showDetails(undefined);
    if (previousId && currentId)
      api<Diff>("revision", { pid, previous: previousId, current: currentId })
        .then((data) => {
          if (active) showDetails(data);
        })
        .catch((error) => {
          if (active) fail(String(error));
        });
    return () => {
      active = false;
    };
  }, [pid, previousId, currentId]);
  useEffect(() => {
    api<Summary[]>(url)
      .then(list)
      .catch((e) => fail(String(e)));
  }, [url]);
  async function read(id: number, row = 0) {
    try {
      fail("");
      display(await api<Entry>(url + "&id=" + id));
      focus(Math.max(0, row - 1));
      search("");
      compare(undefined);
      edit(false);
      if (row)
        requestAnimationFrame(() =>
          document
            .querySelector(".readings tr.highlight")
            ?.scrollIntoView({ block: "center" }),
        );
    } catch (e) {
      fail(String(e));
    }
  }
  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    wait(true);
    fail("");
    const data = Object.fromEntries(new FormData(e.currentTarget));
    try {
      const file = data.file as File,
        ids = data.ids as File;
      const ifcMapping = String(data.ifcMapping ?? "").trim();
      const [sid, item] = String(data.parameterProof ?? "")
        .split("/")
        .map(Number);
      const answer = await api<{ id: number }>("study", {
        kind,
        pid,
        title: data.title,
        discipline: data.discipline,
        overlay: !!data.overlay,
        source: data.source,
        params:
          kind === "checkin_optimization"
            ? checkinParams(data)
            : kind === "economics"
              ? {
                  ...JSON.parse(String(data.economicParams)),
                  optimization_study: Number(data.optimization_study),
                }
              : kind === "rules"
                ? ruleParams(data)
                : kind === "assistant"
                  ? {
                      query: data.question,
                      discipline: data.contextDiscipline,
                      accepted_only: data.acceptedOnly === "on",
                      calculation_study: data.calculationStudy
                        ? Number(data.calculationStudy)
                        : null,
                    }
                  : data.params
                    ? {
                        ...JSON.parse(String(data.params)),
                        method: data.method,
                      }
                    : kind === "ifc"
                      ? {
                          meshValues: Number(data.meshValues ?? 120000),
                          simplifyMm: Number(data.simplifyMm ?? 0),
                        }
                      : kind === "external" && externalProfile
                        ? { profile: externalProfile }
                        : {},
        file: file ? await fileData(file) : undefined,
        filename: file?.name,
        ids: ids?.size ? await fileData(ids) : "",
        did: state.dataset?.id,
        rid: Number(data.rid),
        ifcMapping: ifcMapping ? JSON.parse(ifcMapping) : undefined,
        evidence: data.parameterProof
          ? {
              sid,
              item,
              stage: Number(data.proofStage),
              parameter: data.proofParameter,
              confirmed: data.proofConfirmed === "on",
            }
          : undefined,
      });
      list(await api<Summary[]>(url));
      await read(answer.id);
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  async function review(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    fail("");
    try {
      display(
        await api<Entry>("finding", {
          pid,
          sid: entry?.id,
          item: item + 1,
          ...Object.fromEntries(new FormData(e.currentTarget)),
        }),
      );
    } catch (e) {
      fail(String(e));
    }
  }
  const result = entry?.result;
  const keys = Object.keys(result?.rows[0] ?? {});
  const indexed =
    result?.rows
      .map((r, i) => ({ r, i }))
      .filter(({ r }) =>
        Object.values(r).join(" ").toLowerCase().includes(term.toLowerCase()),
      ) ?? [];
  const lines = (s: Entry) =>
    s.result.rows.map((r, i) =>
      r.Trecho != null
        ? "p. " + r.Página + ", l. " + r.Linha + " · " + r.Trecho
        : "#" + (i + 1) + " · " + JSON.stringify(r),
    );
  const previous = new Set(prior ? lines(prior) : []);
  const current = new Set(entry ? lines(entry) : []);
  return (
    <>
      <section className="panel pad">
        <div className="row between wrap">
          <h2>Estudos do projeto</h2>
          <button className="primary" onClick={() => edit(!expanded)}>
            {expanded ? "Recolher" : "Novo estudo"}
          </button>
        </div>
        {items.length > 0 && (
          <form className="fields">
            <label>
              Filtrar estudos por disciplina
              <select
                value={disciplineFilter}
                onChange={(e) => filterDiscipline(e.target.value)}
              >
                <option value="">Todas</option>
                {disciplines.map((d) => (
                  <option key={d}>{d}</option>
                ))}
              </select>
            </label>
            <label>
              Abrir estudo
              <select
                value={entry?.id ?? ""}
                onChange={(e) => void read(+e.target.value)}
              >
                <option value="" disabled>
                  Selecione…
                </option>
                {items
                  .filter(
                    (s) =>
                      !disciplineFilter ||
                      s.discipline === disciplineFilter ||
                      s.id === entry?.id,
                  )
                  .map((s) => (
                    <option key={s.id} value={s.id}>
                      #{s.id} · {s.title} · {s.discipline} · {date(s.created)}
                    </option>
                  ))}
              </select>
            </label>
          </form>
        )}
        {expanded && (
          <form onSubmit={save}>
            <div className="fields">
              <label>
                Disciplina ou análise
                <select
                  value={kind}
                  onChange={(e) => {
                    choose(e.target.value as Kind);
                    setNetwork("alternatives");
                    chooseProfile("");
                  }}
                >
                  {Object.entries(kinds).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v[0]}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Nome do estudo
                <input
                  key={kind}
                  name="title"
                  maxLength={80}
                  required
                  defaultValue={kinds[kind][0]}
                />
              </label>
            </div>
            <p>{kinds[kind][1]}</p>
            {kind === "assistant" && (
              <>
                <label>
                  Pergunta técnica
                  <input
                    name="question"
                    required
                    maxLength={240}
                    placeholder="Qual o requisito de espera no check-in?"
                  />
                </label>
                <div className="fields">
                  <label>
                    Disciplina da consulta
                    <select name="contextDiscipline">
                      <option value="">Todas</option>
                      {disciplines.map((d) => (
                        <option key={d}>{d}</option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Contexto de cálculo (opcional)
                    <select name="calculationStudy">
                      <option value="">Somente documentos</option>
                      {items
                        .filter(
                          (s) => !["document", "assistant"].includes(s.kind),
                        )
                        .map((s) => (
                          <option key={s.id} value={s.id}>
                            #{s.id} · {s.title}
                          </option>
                        ))}
                    </select>
                  </label>
                </div>
                <label>
                  <input
                    type="checkbox"
                    name="acceptedOnly"
                    style={{ width: "auto", display: "inline" }}
                  />{" "}
                  Somente evidências aceitas
                </label>
                <p>
                  As respostas recuperam trechos literais e resultados
                  registrados, com indicação de evidências insuficientes.
                </p>
              </>
            )}
            {kind === "checkin_optimization" && (
              <CheckinFields
                dataset={state.dataset}
                validations={items.filter(
                  (s) =>
                    s.kind === "rules" &&
                    s.target_dataset_id === state.dataset?.id,
                )}
              />
            )}
            {kind === "economics" && (
              <EconomicFields
                pid={pid}
                sources={items.filter((s) => s.kind === "checkin_optimization")}
              />
            )}
            {kind === "rules" && (
              <RuleFields dataset={state.dataset} sources={items} />
            )}
            {kind === "qualification" && (
              <p>
                Consulte os IDs em Abrir estudo. Os nomes dos indicadores
                precisam coincidir com as colunas dos resultados. Crie um estudo
                de engenharia de referência antes de executar esta conferência.
              </p>
            )}
            {kind in networkExamples && (
              <label>
                Estrutura do estudo
                <select
                  value={network}
                  onChange={(e) => setNetwork(e.target.value as NetworkMode)}
                >
                  <option value="alternatives">
                    Comparar alternativas isoladas
                  </option>
                  <option value="network">Rede de ligações direcionadas</option>
                  <option value="expansion">Comparar reforços da rede</option>
                </select>
              </label>
            )}
            {network !== "alternatives" && (
              <p>
                Use from e to para nomear origem, destino e extremidades de cada
                ligação. O corte de menor capacidade indica os trechos que
                limitam o fluxo.
              </p>
            )}
            {network === "expansion" && (
              <p>
                Informe até oito reforços em upgrades. O orçamento considera o
                custo adicional de cada reforço. Compare o déficit, a capacidade
                e a fronteira de investimento.
              </p>
            )}
            {kind === "geo" && state.dataset && (
              <label>
                <input
                  name="overlay"
                  type="checkbox"
                  style={{ width: "auto", display: "inline" }}
                />{" "}
                Sobrepor P95 da base #{state.dataset.id} pela propriedade desks
              </label>
            )}
            {kind === "benchmark" && (
              <p>
                {state.projects
                  .map((p) => "#" + p.id + " " + p.name)
                  .join(" · ")}
              </p>
            )}
            {kind === "staff" && (
              <label>
                Otimização
                <select name="method">
                  <option value="milp">Programação inteira mista</option>
                  <option value="auto">
                    Seleção automática para menor custo ponderado
                  </option>
                  <option value="auto_pareto">
                    Seleção automática para a fronteira
                  </option>
                  <option value="enumerate">Referência exaustiva</option>
                  <option value="constraints">Restrições com poda</option>
                  <option value="nsga2">NSGA-II</option>
                  <option value="annealing">Recozimento simulado</option>
                  <option value="bayes">Busca bayesiana</option>
                  <option value="robust">
                    Escala robusta a perfis de demanda
                  </option>
                  <option value="benchmark">
                    Comparar métodos com enumeração
                  </option>
                </select>
              </label>
            )}
            {kind in templates ? (
              <label>
                Parâmetros editáveis em JSON
                <textarea
                  key={kind + "-" + network}
                  name="params"
                  rows={10}
                  defaultValue={JSON.stringify(
                    network !== "alternatives"
                      ? networkTemplate(
                          kind as keyof typeof networkExamples,
                          network === "expansion",
                        )
                      : templates[kind as keyof typeof templates],
                    null,
                    2,
                  )}
                  required
                />
              </label>
            ) : null}
            {kind === "external" && (
              <label>
                Operação de intercâmbio
                <select
                  value={externalProfile}
                  onChange={(e) => chooseProfile(e.target.value)}
                >
                  <option value="">Importar resultado normalizado</option>
                  {Object.entries(connectorProfiles).map(([key, label]) => (
                    <option key={key} value={key}>
                      Ensaio sintético · {label}
                    </option>
                  ))}
                </select>
              </label>
            )}
            {kind !== "checkin_optimization" &&
              kind !== "economics" &&
              kind !== "rules" &&
              kind !== "assistant" &&
              (!(kind in templates) || kind === "terminal_validation") &&
              !(kind === "external" && externalProfile) && (
                <label>
                  Arquivo autorizado
                  <input
                    key={kind}
                    name="file"
                    type="file"
                    accept={
                      (
                        {
                          geo: ".geojson,.json",
                          document: ".pdf,.txt,.md",
                          ifc: ".ifc",
                          external: ".json,.csv",
                          terminal_validation: ".csv",
                        } as Record<string, string>
                      )[kind]
                    }
                    required
                  />
                </label>
              )}
            {kind === "terminal_validation" && (
              <p>
                <a href="/sample-validation.csv">
                  Baixar observações sintéticas do Terminal Norte
                </a>
              </p>
            )}
            {kind === "terminal" &&
              items.some((s) => s.kind === "document") && (
                <ParameterEvidence key={pid} pid={pid} />
              )}
            <Discipline
              key={"disc-" + kind}
              document={kind === "document"}
              value={defaultDiscipline[kind]}
            />
            {kind === "ifc" && (
              <label>
                Requisitos IDS opcionais
                <input type="file" name="ids" accept=".ids" />
              </label>
            )}
            {kind === "ifc" && (
              <details>
                <summary>Orçamento de malhas e simplificação</summary>
                <div className="fields">
                  <label>
                    Limite de valores geométricos
                    <input
                      type="number"
                      min={1}
                      max={120000}
                      defaultValue={120000}
                      name="meshValues"
                      required
                    />
                  </label>
                  <label>
                    Deslocamento máximo de vértice (mm)
                    <input
                      type="number"
                      min={0}
                      max={100}
                      step=".1"
                      defaultValue={0}
                      name="simplifyMm"
                      required
                    />
                  </label>
                </div>
                <p>
                  Use 0 mm para visualizar a malha original dentro da cota. A
                  tolerância controla o agrupamento de vértices. Faces
                  degeneradas podem desaparecer na malha simplificada.
                </p>
              </details>
            )}
            {kind === "ifc" && !!state.runs.length && (
              <details>
                <summary>Sobrepor espera calculada em componentes IFC</summary>
                <p>
                  Associe o GUID do componente à quantidade de balcões de um
                  cenário da base selecionada. O componente precisa ter malha
                  disponível.
                </p>
                <p>
                  Cenários da base ·{" "}
                  {state.runs.map((run) => run.desks + " balcões").join(" · ")}
                </p>
                <label>
                  Vínculos por GUID em JSON
                  <textarea
                    name="ifcMapping"
                    rows={3}
                    placeholder={'{"GUID_DO_COMPONENTE": 7}'}
                  />
                </label>
              </details>
            )}
            {kind === "external" && !externalProfile && (
              <label>
                Cenário de referência (JSON)
                <select name="rid" required>
                  {state.runs.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label>
              Fonte, versão e autorização
              <input
                name="source"
                key={"source" + kind + externalProfile}
                required
                maxLength={180}
                defaultValue={
                  kind === "checkin_optimization" ||
                  kind === "economics" ||
                  kind === "rules" ||
                  kind === "assistant" ||
                  (kind in templates && kind !== "terminal_validation") ||
                  (kind === "external" && externalProfile)
                    ? "Hipóteses sintéticas v1"
                    : ""
                }
              />
            </label>
            <button
              disabled={
                busy ||
                (kind === "checkin_optimization" && !state.dataset) ||
                (kind === "economics" &&
                  !items.some((s) => s.kind === "checkin_optimization")) ||
                (kind === "rules" &&
                  !state.dataset &&
                  !items.some((s) => s.kind !== "rules"))
              }
              className="primary"
            >
              {busy ? "Processando…" : "Executar estudo"}
            </button>
          </form>
        )}
        {error && <p className="error">{error}</p>}
      </section>
      {items.some((s) => s.kind === "document") && (
        <Matrix
          key={entry?.id + "-" + entry?.findings.length}
          pid={pid}
          onOpen={read}
        />
      )}
      {entry && result && (
        <section className="panel pad">
          <div className="row between wrap">
            <h2>{entry.title}</h2>
            <div className="actions">
              <a href={"/api/" + url + "&id=" + entry.id + "&export=1"}>
                Exportar dossiê JSON
              </a>
              <a href={"/api/" + url + "&id=" + entry.id + "&format=html"}>
                Relatório HTML do estudo
              </a>
            </div>
          </div>
          <p>{result.message}</p>
          <small>
            {entry.filename} · {date(entry.created)} · {entry.source}
          </small>
          <code>SHA-256 {entry.sha256}</code>
          {entry.params?.calculation && (
            <p>
              Contexto computacional{" "}
              <button
                type="button"
                onClick={() => void read(entry.params!.calculation!.id)}
              >
                {entry.params.calculation.title}
              </button>{" "}
              · SHA-256 {entry.params.calculation.result_sha256}
            </p>
          )}
          {!!entry.params?.sources?.length && (
            <details className="entry">
              <summary>Abrir fontes citadas</summary>
              {entry.params.sources.map((s) => (
                <p key={`${s.sid}/${s.item}`}>
                  <button
                    type="button"
                    onClick={() => void read(s.sid, s.item)}
                  >
                    {s.filename} · p. {s.page}, l. {s.line}
                  </button>
                </p>
              ))}
            </details>
          )}
          {entry.params?.target && (
            <p>
              Origem da validação ·{" "}
              {entry.params.target.kind === "dataset" ? "Base" : "Estudo"} #
              {entry.params.target.id} · SHA-256 {entry.params.target.sha256}
            </p>
          )}
          {entry.params?.previous_validation && (
            <p>
              Validação anterior #{entry.params.previous_validation.id} ·
              SHA-256 {entry.params.previous_validation.sha256}
            </p>
          )}
          {entry.params?.validation && (
            <p>
              Validação vinculada #{entry.params.validation.id} ·{" "}
              {entry.params.validation.divergences} regras divergentes ·{" "}
              {entry.params.validation.human_review} em revisão humana
            </p>
          )}
          {entry.kind === "checkin_optimization" && entry.params?.dataset && (
            <p>
              Base de passageiros #{entry.params.dataset.id} ·{" "}
              {entry.params.dataset.synthetic
                ? "Dados sintéticos"
                : "Base importada"}{" "}
              · SHA-256 {entry.params.dataset.sha256}
            </p>
          )}
          {result.optimization && (
            <OptimizationView result={result.optimization} />
          )}
          {entry.params?.optimization && (
            <p>
              Estudo de origem{" "}
              <button
                type="button"
                onClick={() => void read(entry.params!.optimization!.id)}
              >
                #{entry.params.optimization.id}
              </button>{" "}
              · SHA-256 do resultado {entry.params.optimization.result_sha256}
            </p>
          )}
          {entry.parameter_evidence && (
            <p>
              {entry.parameter_evidence.stage_name} ·{" "}
              {entry.parameter_evidence.parameter === "service_s"
                ? "atendimento"
                : "caminhada"}{" "}
              · {entry.parameter_evidence.seconds} s ·{" "}
              <a
                href={
                  "/api/original?pid=" +
                  pid +
                  "&id=" +
                  entry.parameter_evidence.sid
                }
              >
                {entry.parameter_evidence.filename}
              </a>{" "}
              p. {entry.parameter_evidence.excerpt.Página}, l.{" "}
              {entry.parameter_evidence.excerpt.Linha} · Revisão de{" "}
              {entry.parameter_evidence.checked_by} · Confirmação de{" "}
              {entry.parameter_evidence.confirmed_by}
            </p>
          )}
          {entry.kind === "document" && (
            <p>
              <a href={"/api/original?pid=" + pid + "&id=" + entry.id}>
                Baixar arquivo de origem
              </a>
            </p>
          )}
          {result.features && (
            <MapView
              features={result.features}
              rows={result.rows}
              route={entry.kind === "route"}
              previous={
                entry.kind === "geo" ? prior?.result.features : undefined
              }
            />
          )}
          {!!result.meshes?.length && (
            <Suspense fallback={<p>Carregando malhas…</p>}>
              <Spatial
                meshes={result.meshes}
                focus={String(result.rows[item]?.GUID ?? "")}
              />
            </Suspense>
          )}
          {result.meshes?.some((mesh) => mesh.waitStatus) && (
            <p className="ifc-palette">
              <span>Dentro da meta</span>
              <span>Acima da meta</span> · P95 do cenário vinculado
            </p>
          )}
          {(entry.kind === "apron_flow" || entry.kind === "rail_timetable") &&
            !!result.checks?.length && (
              <details className="decision" open={!result.rows.length}>
                <summary>
                  {entry.kind === "rail_timetable"
                    ? "Conflitos identificados nas grades"
                    : result.rows.length
                      ? "Recursos disputados nas alternativas"
                      : "Diagnóstico da inviabilidade"}
                </summary>
                <div className="scroll">
                  <table>
                    <thead>
                      <tr>
                        {Object.keys(result.checks[0]).map((key) => (
                          <th scope="col" key={key}>
                            {key}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {result.checks.map((check, i) => (
                        <tr key={i}>
                          {Object.entries(check).map(([key, value]) => (
                            <td key={key}>{cell(value)}</td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
            )}
          {entry.kind !== "apron_flow" &&
            entry.kind !== "rail_timetable" &&
            result.checks?.map((c, i) => (
              <p key={i}>
                {Object.entries(c)
                  .map(([k, v]) => k + " • " + cell(v))
                  .join(" / ")}
              </p>
            ))}
          {result.profile && (
            <>
              <h3>Balanço por período</h3>
              <p>{result.profile.message}</p>
              <div className="scroll">
                <table>
                  <thead>
                    <tr>
                      {Object.keys(result.profile.rows[0]).map((name) => (
                        <th key={name}>{name}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {result.profile.rows.map((row, i) => (
                      <tr key={i}>
                        {Object.entries(row).map(([name, value]) => (
                          <td key={name}>{cell(value)}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
          {result.apron && (
            <Suspense fallback={<p>Carregando plano de circulação…</p>}>
              <ApronPlan result={result.apron} />
            </Suspense>
          )}
          {!!result.alignments?.length && (
            <Suspense fallback={<p>Carregando perfil longitudinal…</p>}>
              <RouteProfile alignments={result.alignments} />
            </Suspense>
          )}
          {!!result.sensitivity?.length && (
            <>
              <h3>Sensibilidade à demanda anual</h3>
              <div className="scroll">
                <table>
                  <thead>
                    <tr>
                      {Object.keys(result.sensitivity[0]).map((name) => (
                        <th scope="col" key={name}>
                          {name}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {result.sensitivity.map((row, i) => (
                      <tr key={i}>
                        {Object.entries(row).map(([key, value]) => (
                          <td key={key}>
                            {typeof value === "number"
                              ? value.toLocaleString("pt-BR", {
                                  minimumFractionDigits: 2,
                                  maximumFractionDigits: 2,
                                })
                              : cell(value)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
          {[result.details, ...(result.sections ?? [])]
            .filter((section) => !!section?.rows.length)
            .map(
              (section) =>
                section && (
                  <div key={section.title}>
                    <h3>{section.title}</h3>
                    <p>{section.message}</p>
                    <div className="scroll">
                      <table>
                        <thead>
                          <tr>
                            {Object.keys(section.rows[0]).map((name) => (
                              <th scope="col" key={name}>
                                {name}
                              </th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {section.rows.map((row, i) => (
                            <tr key={i}>
                              {Object.entries(row).map(([key, value]) => (
                                <td key={key}>{cell(value)}</td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                ),
            )}
          <form>
            <div className="fields">
              <label>
                Buscar nos resultados
                <input
                  type="search"
                  value={term}
                  onChange={(e) => search(e.target.value)}
                />
              </label>
              <label>
                Comparar com
                <select
                  value={prior?.id ?? ""}
                  onChange={(e) =>
                    e.target.value
                      ? api<Entry>(url + "&id=" + e.target.value)
                          .then(compare)
                          .catch((e) => fail(String(e)))
                      : compare(undefined)
                  }
                >
                  <option value="">Escolha uma revisão</option>
                  {items
                    .filter((s) => s.kind === entry.kind && s.id !== entry.id)
                    .map((s) => (
                      <option key={s.id} value={s.id}>
                        #{s.id} · {s.title}
                      </option>
                    ))}
                </select>
              </label>
            </div>
          </form>
          {prior && (
            <details open>
              <summary>
                {revision
                  ? "Mudanças por identificador"
                  : entry.kind === "document"
                    ? "Alterações entre documentos"
                    : "Alterações por posição · + atual e − revisão anterior"}
              </summary>
              {details && <RevisionDetails details={details} />}
              {revision && (
                <>
                  {entry.kind === "geo" && (
                    <p>
                      Revisão anterior tracejada em laranja. Revisão atual em
                      linha contínua. A correspondência usa ID da feição ou nome
                      único.
                    </p>
                  )}
                  {revision.ambiguous && (
                    <p>
                      Há componentes sem identificador ou com chaves duplicadas.
                      Confira essas feições na visualização.
                    </p>
                  )}
                  {revision.changes.length === 0 && (
                    <p>
                      Nenhuma mudança detectada nos componentes identificados.
                    </p>
                  )}
                  {revision.changes.map((change) => (
                    <p key={change.id}>
                      <strong>
                        {change.status} · {change.label}
                      </strong>{" "}
                      · {change.detail}
                    </p>
                  ))}
                </>
              )}
              {entry.kind === "ifc" && !!prior.result.meshes?.length && (
                <Suspense fallback={<p>Carregando revisão…</p>}>
                  <h3>Revisão anterior</h3>
                  <Spatial
                    meshes={prior.result.meshes}
                    focus={String(result.rows[item]?.GUID ?? "")}
                  />
                </Suspense>
              )}
              {!revision &&
                entry.kind !== "document" &&
                [...current]
                  .filter((t) => !previous.has(t))
                  .map((t) => <p key={t}>+ {t}</p>)}
              {!revision &&
                entry.kind !== "document" &&
                [...previous]
                  .filter((t) => !current.has(t))
                  .map((t) => <p key={t}>− {t}</p>)}
            </details>
          )}
          <small>
            {indexed.length} registros · selecione a linha para registrar sua
            revisão
          </small>
          <div className="scroll readings">
            <table>
              <thead>
                <tr>
                  <th>Item</th>
                  {keys.map((k) => (
                    <th key={k}>{k}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {indexed.map(({ r, i }) => (
                  <tr
                    className={item === i ? "highlight" : ""}
                    onClick={() => focus(i)}
                    key={i}
                  >
                    <td>
                      <button className="plain">#{i + 1}</button>
                    </td>
                    {keys.map((k) => (
                      <td key={k}>{cell(r[k])}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {result.rows[item] && indexed.some((r) => r.i === item) && (
            <form key={entry.id + "-" + item} onSubmit={review}>
              <h3>Revisão do item #{item + 1}</h3>
              <div className="fields">
                <label>
                  Responsável
                  <input name="author" required />
                </label>
                <label>
                  Decisão
                  <select name="decision">
                    <option>Solicitar correção</option>
                    <option>Aceitar evidência</option>
                    <option>Descartar</option>
                  </select>
                </label>
              </div>
              <label>
                Justificativa
                <input name="reason" maxLength={500} required />
              </label>
              <button>Registrar revisão</button>
            </form>
          )}
          {entry.findings.map((f, i) => (
            <p key={i}>
              #{f.item} · {f.decision} · {f.author} · {f.reason}
            </p>
          ))}
          {entry.kind === "ifc" && entry.findings.length > 0 && (
            <a href={"/api/bcf?pid=" + pid + "&id=" + entry.id}>
              Exportar apontamentos BCF
            </a>
          )}
        </section>
      )}
    </>
  );
}
