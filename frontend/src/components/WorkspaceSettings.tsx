import { LockKeyhole, Settings2, ShieldCheck } from "lucide-react";
import type { Locale, PreviewSimulationMode } from "../lib/maleContract";
import PreviewStateBar from "./PreviewStateBar";

const copy = {
  en: {
    generalEyebrow: "SETTINGS · WORKSPACE",
    generalTitle: "General settings",
    prefEyebrow: "SETTINGS · DISPLAY",
    prefTitle: "Display preferences",
    intro:
      "Configure interface language, review read-only architecture boundaries, and control the frontend preview simulation state.",
    language: "Interface language",
    languageHint: "Applies immediately across navigation, Job Center, Approvals, and Operations.",
    density: "Table density",
    compact: "Compact rows",
    comfortable: "Comfortable rows",
    contractTitle: "Backend integration contract",
    contractBody:
      "The React UI communicates exclusively through the typed MaleBackendAdapter contract (frontend/src/lib/maleContract.ts). Direct filesystem reads, Python imports, and unapproved job execution are disabled by design.",
    readOnly: "Read-only boundary enforced: No exchange orders or API keys accepted.",
  },
  es: {
    generalEyebrow: "CONFIGURACIÓN · ESPACIO DE TRABAJO",
    generalTitle: "Configuración general",
    prefEyebrow: "CONFIGURACIÓN · VISUALIZACIÓN",
    prefTitle: "Preferencias de pantalla",
    intro:
      "Configura el idioma, revisa los límites de solo lectura y controla el estado de simulación de vista previa del frontend.",
    language: "Idioma de la interfaz",
    languageHint: "Se aplica de inmediato en navegación, Centro de Trabajos, Aprobaciones y Operaciones.",
    density: "Densidad de tablas",
    compact: "Filas compactas",
    comfortable: "Filas cómodas",
    contractTitle: "Contrato de integración backend",
    contractBody:
      "La interfaz React se comunica únicamente mediante el contrato tipado MaleBackendAdapter (frontend/src/lib/maleContract.ts). La lectura directa de disco, Python y ejecución sin aprobación están deshabilitadas.",
    readOnly: "Límite de solo lectura activo: no se aceptan órdenes de trading ni API keys.",
  },
};

export default function WorkspaceSettings({
  section,
  locale,
  onLocaleChange,
  compactTables,
  onCompactChange,
  mode,
  onModeChange,
}: {
  section: "general-settings" | "preferences";
  locale: Locale;
  onLocaleChange: (next: Locale) => void;
  compactTables: boolean;
  onCompactChange: (next: boolean) => void;
  mode: PreviewSimulationMode;
  onModeChange: (next: PreviewSimulationMode) => void;
}) {
  const t = copy[locale];
  const isPref = section === "preferences";

  return (
    <div className="approvals-workspace">
      <PreviewStateBar locale={locale} mode={mode} onModeChange={onModeChange} />

      <section className="approvals-intro">
        <div>
          <span className="section-kicker">{isPref ? t.prefEyebrow : t.generalEyebrow}</span>
          <h2>{isPref ? t.prefTitle : t.generalTitle}</h2>
          <p>{t.intro}</p>
        </div>
      </section>

      <div className="approvals-lower-grid">
        <section className="panel approvals-policy">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">PREFERENCES</span>
              <h2>{isPref ? t.prefTitle : t.generalTitle}</h2>
            </div>
            <Settings2 size={18} />
          </div>

          <div className="settings-form-stack">
            <label className="job-field">
              <span>{t.language}</span>
              <select
                value={locale}
                onChange={(e) => onLocaleChange(e.target.value as Locale)}
              >
                <option value="en">English</option>
                <option value="es">Español</option>
              </select>
              <small>{t.languageHint}</small>
            </label>

            <label className="job-field">
              <span>{t.density}</span>
              <select
                value={compactTables ? "compact" : "comfortable"}
                onChange={(e) => onCompactChange(e.target.value === "compact")}
              >
                <option value="comfortable">{t.comfortable}</option>
                <option value="compact">{t.compact}</option>
              </select>
            </label>
          </div>
        </section>

        <section className="panel approvals-audit">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">ARCHITECTURE BOUNDARY</span>
              <h2>{t.contractTitle}</h2>
            </div>
            <ShieldCheck size={18} />
          </div>
          <p className="approvals-panel-intro">{t.contractBody}</p>
          <div className="approvals-boundary">
            <LockKeyhole size={16} />
            <div>
              <b>Read-only & Approval-Gated</b>
              <p>{t.readOnly}</p>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
