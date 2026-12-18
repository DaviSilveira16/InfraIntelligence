import { Pareto } from "./Comparison";
import { type Base } from "./model";

export function CheckinFields({
  dataset,
  validations = [],
}: {
  dataset: Base | null;
  validations?: { id: number; title: string }[];
}) {
  if (!dataset)
    return <p>Importe uma base de passageiros antes de otimizar.</p>;
  return (
    <>
      <p>
        Base #{dataset.id} · {dataset.count} passageiros ·{" "}
        {dataset.synthetic ? "Dados sintéticos" : "Base importada"}
      </p>
      {validations.length > 0 && (
        <label>
          Validação de origem (opcional)
          <select name="validation_study">
            <option value="">Sem validação adicional vinculada</option>
            {validations.map((v) => (
              <option key={v.id} value={v.id}>
                #{v.id} · {v.title}
              </option>
            ))}
          </select>
        </label>
      )}
      <div className="fields">
        <label>
          Mínimo de balcões
          <input
            name="minimum"
            type="number"
            min={1}
            max={64}
            required
            defaultValue={6}
          />
        </label>
        <label>
          Máximo de balcões
          <input
            name="maximum"
            type="number"
            min={1}
            max={64}
            required
            defaultValue={8}
          />
        </label>
        <label>
          Limite P95 (s)
          <input
            name="target_s"
            type="number"
            min={0}
            max={14400}
            required
            defaultValue={dataset.limit * 60}
          />
        </label>
        <label>
          Tarifa por balcão-hora (R$)
          <input
            name="rate"
            type="number"
            min={0.01}
            max={100000}
            step={0.01}
            required
            defaultValue={dataset.rate / 100}
          />
        </label>
        <label>
          Orçamento por turno (R$, opcional)
          <input
            name="budget"
            type="number"
            min={0}
            max={10000000000}
            step={0.01}
          />
        </label>
        <label>
          Objetivo
          <select name="objective">
            <option value="cost">Menor custo viável</option>
            <option value="wait">Menor P95 viável</option>
            <option value="pareto">Fronteira de Pareto</option>
          </select>
        </label>
      </div>
      <p>
        Todos os inteiros da faixa serão avaliados. Meta, tarifa e orçamento são
        premissas deste estudo, preservando a base original.
      </p>
    </>
  );
}

export function checkinParams(data: Record<string, FormDataEntryValue>) {
  return {
    minimum: Number(data.minimum),
    maximum: Number(data.maximum),
    target_s: Number(data.target_s),
    rate_cents: Math.round(Number(data.rate) * 100),
    budget_cents:
      data.budget === "" ? null : Math.round(Number(data.budget) * 100),
    objective: data.objective,
    validation_study: data.validation_study
      ? Number(data.validation_study)
      : null,
  };
}

export type Optimization = {
  status: "optimal" | "infeasible" | "pareto_complete";
  evaluated: number;
  expected: number;
  feasible_count: number;
  selected: number | null;
  frontier: number[];
  alternatives: {
    id: number;
    desks: number;
    result: { cost: number; p95: number; feasible: boolean };
  }[];
};

export function OptimizationView({ result }: { result: Optimization }) {
  return (
    <>
      <p>
        {result.evaluated}/{result.expected} alternativas avaliadas ·{" "}
        {result.feasible_count} viáveis · {result.frontier.length} na fronteira
      </p>
      <Pareto
        state={{
          frontier: result.frontier,
          runs: result.alternatives.map((a) => ({
            ...a,
            name: `${a.desks} balcões`,
          })),
        }}
      />
    </>
  );
}
