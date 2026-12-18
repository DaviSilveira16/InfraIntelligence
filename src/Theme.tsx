import { useState } from "react";
import { Moon, Sun, Eclipse, ChevronDown } from "lucide-react";

const themes = {
  light: { name: "Branco", icon: Sun },
  night: { name: "Noturno", icon: Moon },
  dracula: { name: "Dracula", icon: Eclipse },
};
type Theme = keyof typeof themes;
const storageKey = "infraintelligence.theme";
function initialTheme(): Theme {
  try {
    const saved = localStorage.getItem(storageKey);
    if (saved === "dracula" || saved === "night") return saved;
  } catch {
    /* Armazenamento desativado no navegador. */
  }
  return "light";
}
document.documentElement.dataset.theme = initialTheme();

export function ThemePicker() {
  const [theme, setTheme] = useState(initialTheme);
  const Icon = themes[theme].icon;
  function choose(value: Theme) {
    document.documentElement.dataset.theme = value;
    setTheme(value);
    try {
      localStorage.setItem(storageKey, value);
    } catch {
      /* Vale até fechar a página. */
    }
  }
  return (
    <label className="theme-picker" title={"Tema • " + themes[theme].name}>
      <Icon size={16} aria-hidden />
      <span>{themes[theme].name}</span>
      <ChevronDown size={14} aria-hidden />
      <select
        aria-label="Tema"
        value={theme}
        onChange={(e) => choose(e.target.value as Theme)}
      >
        {Object.entries(themes).map(([id, t]) => (
          <option key={id} value={id}>
            {t.name}
          </option>
        ))}
      </select>
    </label>
  );
}
