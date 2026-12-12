import { useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  FileCheck2,
  FileText,
  Loader2,
  LockKeyhole,
} from "lucide-react";
import type {
  Locale,
  PreviewSimulationMode,
  ReportArtifactRecord,
} from "../lib/maleContract";
import PreviewStateBar from "./PreviewStateBar";
import EvidenceBundlePanel from "./EvidenceBundlePanel";

const copy = {
  en: {
    eyebrow: "REPORTS · ARTIFACTS & EVIDENCE",
    title: "Report library",
    intro:
      "Browse PDF reports and SHA-256 evidence bundles. Artifacts are displayed only when confirmed by the Local Engine.",
    emptyTitle: "No confirmed reports available",
    emptyDisconnected:
      "Reports are not inferred or read directly from the local filesystem. Connect the Local Engine adapter to view confirmed PDF artifacts.",
    emptyConnected: "The backend confirmed zero generated reports in this workspace.",
    loading: "Querying confirmed report artifacts…",
    errorTitle: "Unable to retrieve report catalog",
    errorCopy: "Simulated backend error (ARTIFACT_INDEX_UNAVAILABLE).",
    evidenceHeading: "Evidence bundle & provenance",
    unconfirmedNotice:
      "DEMO FIXTURE ONLY — fileConfirmedByBackend is false; no local PDF file is served in browser preview.",
    inspect: "Inspect evidence bundle",
    hide: "Hide evidence",
  },
  es: {
    eyebrow: "INFORMES · ARTEFACTOS Y EVIDENCIA",
    title: "Biblioteca de informes",
    intro:
      "Explora informes PDF y paquetes de evidencia SHA-256. Solo se muestran artefactos confirmados por Local Engine.",
    emptyTitle: "No hay informes confirmados disponibles",
    emptyDisconnected:
      "Los informes no se infieren ni se leen directamente del disco. Conecta el adaptador de Local Engine para ver PDFs confirmados.",
    emptyConnected: "El backend confirmó cero informes generados en este espacio.",
    loading: "Consultando artefactos de informes confirmados…",
    errorTitle: "No se pudo obtener el catálogo de informes",
    errorCopy: "Error simulado del backend (ARTIFACT_INDEX_UNAVAILABLE).",
    evidenceHeading: "Paquete de evidencia y procedencia",
    unconfirmedNotice:
      "SOLO EJEMPLO DEMO — fileConfirmedByBackend es false; no hay un archivo PDF real servido en esta vista previa.",
    inspect: "Inspeccionar evidencia",
    hide: "Ocultar evidencia",
  },
};

export default function ReportLibrary({
  locale,
  mode,
  onModeChange,
  reports,
}: {
  locale: Locale;
  mode: PreviewSimulationMode;
  onModeChange: (next: PreviewSimulationMode) => void;
  reports: ReportArtifactRecord[];
}) {
  const t = copy[locale];
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const visibleReports = mode === "demo" ? reports : [];

  return (
    <div className="approvals-workspace">
      <PreviewStateBar locale={locale} mode={mode} onModeChange={onModeChange} />

      <section className="approvals-intro">
        <div>
          <span className="section-kicker">{t.eyebrow}</span>
          <h2>{t.title}</h2>
          <p>{t.intro}</p>
        </div>
        <span className={`approvals-preview ${mode === "demo" ? "is-demo" : ""}`}>
          {mode === "demo" ? "DEMO FIXTURES · NOT LIVE PDFS" : "PREVIEW · BACKEND NOT CONNECTED"}
        </span>
      </section>

      <section className="panel approvals-inbox">
        {mode === "loading" ? (
          <div className="approvals-empty-state" role="status" aria-live="polite">
            <span className="approvals-empty-icon">
              <Loader2 size={24} className="spin" />
            </span>
            <b>{t.loading}</b>
          </div>
        ) : mode === "error" ? (
          <div className="approvals-empty-state is-error" role="alert">
            <span className="approvals-empty-icon">
              <AlertTriangle size={24} />
            </span>
            <b>{t.errorTitle}</b>
            <p>{t.errorCopy}</p>
          </div>
        ) : visibleReports.length === 0 ? (
          <div className="approvals-empty-state">
            <span className="approvals-empty-icon">
              <BookOpen size={24} />
            </span>
            <b>{t.emptyTitle}</b>
            <p>{mode === "empty" ? t.emptyConnected : t.emptyDisconnected}</p>
          </div>
        ) : (
          <div className="report-library-grid">
            {visibleReports.map((rep) => {
              const isOpen = expandedId === rep.reportId;
              return (
                <article className="report-card" key={rep.reportId}>
                  <div className="report-card-top">
                    <span className="report-icon">
                      <FileText size={19} />
                    </span>
                    <div>
                      <span className="demo-pill">DEMO SAMPLE</span>
                      <h3>{rep.title}</h3>
                      <small>
                        {rep.generatedAtUtc} · <code>{rep.relativePath}</code>
                      </small>
                    </div>
                  </div>

                  <div className="report-card-meta">
                    <span>
                      <LockKeyhole size={13} /> {t.unconfirmedNotice}
                    </span>
                  </div>

                  <div className="report-card-actions">
                    <button
                      type="button"
                      className="secondary-button"
                      aria-expanded={isOpen}
                      onClick={() => setExpandedId(isOpen ? null : rep.reportId)}
                    >
                      <FileCheck2 size={14} />
                      {isOpen ? t.hide : t.inspect}
                    </button>
                  </div>

                  {isOpen && (
                    <div className="report-evidence-box">
                      <EvidenceBundlePanel
                        locale={locale}
                        status={rep.binance_evidence_status ?? "not_exercised"}
                        bundles={rep.binance_evidence_bundles ?? []}
                        isDemo={rep.isDemo}
                      />
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
