import fs from "node:fs";
import { execFileSync } from "node:child_process";
const packages = execFileSync(
  ".venv/Scripts/python.exe",
  [
    "-c",
    `
from importlib.metadata import distribution
from importlib.metadata import PackageNotFoundError
from pathlib import Path
for filename,use in (("requirements.txt","aplicação"),("requirements-corporate.txt","ensaio corporativo")):
    for line in Path(filename).read_text().splitlines():
        if not line.strip() or line.startswith("#"): continue
        name,version=line.split("==")
        try:
            m=distribution(name.split("[")[0]).metadata
        except PackageNotFoundError:
            print(f"{name} | {version} | conferir distribuição (opcional ausente) | {use}")
            continue
        license=m.get("License-Expression") or m.get("License") or next((c.split(" :: ")[-1] for c in m.get_all("Classifier",[]) if c.startswith("License ::") and "Approved" != c.split()[-1]), "conferir distribuição")
        print(f"{name} | {version} | {license.splitlines()[0][:100]} | {use}")
`,
  ],
  { encoding: "utf8", env: { ...process.env, PYTHONUTF8: "1" } },
);
const lock = JSON.parse(fs.readFileSync("package-lock.json"));
const entries = Object.entries(lock.packages).filter(([path]) => path);
const rows = entries.map(([path, v]) =>
  [
    path.split("node_modules/").at(-1),
    v.version,
    v.license ||
      (fs.existsSync(path + "/package.json")
        ? JSON.parse(fs.readFileSync(path + "/package.json")).license
        : null) ||
      "conferir distribuição",
    v.dev ? "desenvolvimento" : "aplicação",
  ].join(" | "),
);
fs.writeFileSync(
  "docs/LICENSES.md",
  `# Inventário de dependências

Dependências instaladas ou opcionais do lockfile. Para redistribuição, conferir avisos completos por versão e plataforma. As licenças dos fornecedores de simuladores ficam fora deste inventário.

Pacote | Versão | Licença declarada | Uso
---|---|---|---
Python | 3.11.9 | PSF | execução
SQLite | biblioteca do Python | domínio público | banco
${packages.trim()}
${rows.join("\n")}
`,
);
