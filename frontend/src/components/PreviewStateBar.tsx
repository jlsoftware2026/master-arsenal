import { AlertTriangle, Database, Loader2, PlugZap, Sparkles, WifiOff } from "lucide-react";
import type { Locale, PreviewSimulationMode } from "../lib/maleContract";

const copy = {
  en: {
    label: "Backend adapter state",
    disconnected: "Disconnected",
    loading: "Loading",
    error: "Error",
    empty: "No data",
    demo: "Demo simulation",
    hintDisconnected: "Default state. No backend endpoints or local filesystem access are wired yet.",
    hintLoading: "Simulating in-flight backend request state.",
    hintError: "Simulating recoverable backend transport or validation failure.",
    hintEmpty: "Simulating a connected backend confirming zero records.",
    hintDemo: "Interactive DEMO fixtures active. All actions affect browser memory only.",
  },
  es: {
    label: "Estado del adaptador backend",
    disconnected: "Desconectado",
    loading: "Cargando",
    error: "Error",
    empty: "Sin datos",
    demo: "Simulación demo",
    hintDisconnected: "Estado por defecto. No hay endpoints ni acceso directo al sistema de archivos.",
    hintLoading: "Simulando solicitud en curso hacia el backend.",
    hintError: "Simulando error recuperable de transporte o validación.",
    hintEmpty: "Simulando backend conectado que confirma cero registros.",
    hintDemo: "Datos DEMO interactivos activos. Toda acción afecta solo la memoria del navegador.",
  },
};

const modes: PreviewSimulationMode[] = ["disconnected", "loading", "error", "empty", "demo"];

export default function PreviewStateBar({
  locale,
  mode,
  onModeChange,
}: {
  locale: Locale;
  mode: PreviewSimulationMode;
  onModeChange: (next: PreviewSimulationMode) => void;
}) {
  const t = copy[locale];
  const hints: Record<PreviewSimulationMode, string> = {
    disconnected: t.hintDisconnected,
    loading: t.hintLoading,
    error: t.hintError,
    empty: t.hintEmpty,
    demo: t.hintDemo,
  };

  return (
    <section
      className={`preview-state-bar mode-${mode}`}
      aria-label={t.label}
    >
      <div className="preview-state-summary">
        <span className="preview-state-icon" aria-hidden="true">
          {mode === "disconnected" && <WifiOff size={15} />}
          {mode === "loading" && <Loader2 size={15} className="spin" />}
          {mode === "error" && <AlertTriangle size={15} />}
          {mode === "empty" && <Database size={15} />}
          {mode === "demo" && <Sparkles size={15} />}
        </span>
        <div>
          <b>{t.label}: {t[mode]}</b>
          <small>{hints[mode]}</small>
        </div>
      </div>

      <div className="preview-state-pills" role="group" aria-label={t.label}>
        {modes.map((item) => (
          <button
            key={item}
            type="button"
            className={mode === item ? "active" : ""}
            aria-pressed={mode === item}
            onClick={() => onModeChange(item)}
          >
            {item === "demo" && <PlugZap size={12} />}
            <span>{t[item]}</span>
          </button>
        ))}
      </div>
    </section>
  );
}
