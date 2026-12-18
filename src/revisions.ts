export type Row = Record<string, string | number | boolean | null>;
export type Change = {
  id: string;
  label: string;
  status: "Incluído" | "Removido" | "Alterado";
  detail: string;
};

function index<T>(items: T[], key: (item: T) => string) {
  const indexed = new Map<string, T>();
  const duplicates = new Set<string>();
  for (const item of items) {
    const id = key(item);
    if (!id || indexed.has(id)) duplicates.add(id);
    else indexed.set(id, item);
  }
  for (const duplicate of duplicates) indexed.delete(duplicate);
  return { indexed, duplicates };
}

export function compareSpatial<T>(
  previous: T[],
  current: T[],
  key: (item: T) => string,
  label: (item: T) => string,
  details: (old: T, now: T) => string,
) {
  const a = index(previous, key),
    b = index(current, key);
  const ignored = new Set([...a.duplicates, ...b.duplicates]);
  const changes: Change[] = [];
  for (const id of new Set([...a.indexed.keys(), ...b.indexed.keys()])) {
    if (ignored.has(id)) continue;
    const old = a.indexed.get(id),
      now = b.indexed.get(id);
    if (old && now) {
      const detail = details(old, now);
      if (detail)
        changes.push({ id, label: label(now), status: "Alterado", detail });
    } else if (now) {
      changes.push({
        id,
        label: label(now),
        status: "Incluído",
        detail: "Aparece na revisão atual",
      });
    } else if (old) {
      changes.push({
        id,
        label: label(old),
        status: "Removido",
        detail: "Consta apenas na revisão anterior",
      });
    }
  }
  return { changes, ambiguous: ignored.size > 0 };
}

export function changedFields(old: Row, now: Row, keys: string[]) {
  return keys.filter((key) => (old[key] ?? null) !== (now[key] ?? null));
}
