import { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clock3,
  Loader2,
  LockKeyhole,
  Play,
  ShieldCheck,
} from "lucide-react";
import type {
  Locale,
  MaJobEnvelope,
  PreviewSimulationMode,
} from "../lib/maleContract";
import PreviewStateBar from "./PreviewStateBar";
import EvidenceBundlePanel from "./EvidenceBundlePanel";

const copy = {
  en: {
    eyebrow: "OPERATIONS · EXECUTION LIFECYCLE",
    title: "Execution history",
    intro:
      "Track validated, running, completed, and cancelled jobs. Only explicitly approved (validated) jobs can proceed to execution.",
    emptyTitle: "No execution records available",
    emptyDisconnected:
      "Local Engine is disconnected. Historical and active execution runs will appear after backend integration.",
    emptyConnected: "The backend adapter confirmed zero execution records.",
    loading: "Loading execution history…",
    errorTitle: "Failed to fetch execution history",
    errorCopy: "Simulated backend transport failure (ENGINE_UNREACHABLE).",
    runDemo: "Simulate run (Demo)",
    needsApproval: "Awaiting approval",
    colJob: "Job & Skill",
    colState: "Lifecycle State",
    colApproval: "Approval",
    colUpdated: "Updated (UTC)",
    colAction: "Action",
    demoBanner: "DEMO SIMULATION · No real Python process or PDF generation occurs.",
  },
  es: {
    eyebrow: "OPERACIONES · CICLO DE EJECUCIÓN",
    title: "Historial de ejecución",
    intro:
      "Supervisa trabajos validados, en ejecución, completados o cancelados. Solo trabajos aprobados explícitamente (validated) pueden ejecutarse.",
    emptyTitle: "No hay registros de ejecución disponibles",
    emptyDisconnected:
      "Local Engine está desconectado. Las ejecuciones históricas y activas aparecerán tras integrar el backend.",
    emptyConnected: "El adaptador backend confirmó cero registros de ejecución.",
    loading: "Cargando historial de ejecución…",
    errorTitle: "Error al obtener historial de ejecución",
    errorCopy: "Fallo simulado de transporte backend (ENGINE_UNREACHABLE).",
    runDemo: "Simular ejecución (Demo)",
    needsApproval: "Esperando aprobación",
    colJob: "Trabajo y Skill",
    colState: "Estado",
    colApproval: "Aprobación",
    colUpdated: "Actualizado (UTC)",
    colAction: "Acción",
    demoBanner: "SIMULACIÓN DEMO · No ejecuta procesos Python ni genera PDFs reales.",
  },
};

export default function ExecutionHistory({
  locale,
  mode,
  onModeChange,
  jobs,
  onSimulateRun,
}: {
  locale: Locale;
  mode: PreviewSimulationMode;
  onModeChange: (next: PreviewSimulationMode) => void;
  jobs: MaJobEnvelope[];
  onSimulateRun: (jobId: string) => void;
}) {
  const t = copy[locale];
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const visibleJobs = mode === "demo" ? jobs : [];
  const selected = visibleJobs.find((j) => j.jobId === selectedJobId) ?? null;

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
          {mode === "demo" ? t.demoBanner : "PREVIEW · BACKEND NOT CONNECTED"}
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
        ) : visibleJobs.length === 0 ? (
          <div className="approvals-empty-state">
            <span className="approvals-empty-icon">
              <Clock3 size={24} />
            </span>
            <b>{t.emptyTitle}</b>
            <p>{mode === "empty" ? t.emptyConnected : t.emptyDisconnected}</p>
          </div>
        ) : (
          <div className="activity-table-wrap">
            <table className="activity-table">
              <thead>
                <tr>
                  <th>{t.colJob}</th>
                  <th>{t.colState}</th>
                  <th>{t.colApproval}</th>
                  <th>{t.colUpdated}</th>
                  <th>{t.colAction}</th>
                </tr>
              </thead>
              <tbody>
                {visibleJobs.map((job) => (
                  <tr
                    key={job.jobId}
                    className={selected?.jobId === job.jobId ? "row-selected" : ""}
                    onClick={() => setSelectedJobId(job.jobId)}
                  >
                    <td>
                      <div className="job-name">
                        <span>
                          <b>{job.jobType}</b>
                          <small>
                            <code>{job.jobId.slice(0, 14)}…</code> · DEMO
                          </small>
                        </span>
                      </div>
                    </td>
                    <td>
                      <span className={`lifecycle-pill state-${job.lifecycleState}`}>
                        {job.lifecycleState}
                      </span>
                    </td>
                    <td>
                      {job.approval.granted ? (
                        <span className="approval-yes">
                          <CheckCircle2 size={14} /> Granted
                        </span>
                      ) : (
                        <span className="approval-no">
                          <LockKeyhole size={14} /> {t.needsApproval}
                        </span>
                      )}
                    </td>
                    <td>{job.updatedAtUtc}</td>
                    <td>
                      {job.lifecycleState === "validated" && job.approval.granted ? (
                        <button
                          type="button"
                          className="primary-button compact-btn"
                          onClick={(e) => {
                            e.stopPropagation();
                            onSimulateRun(job.jobId);
                          }}
                        >
                          <Play size={13} />
                          {t.runDemo}
                        </button>
                      ) : (
                        <span className="muted-dash">—</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {selected && (
          <div className="execution-detail-block">
            <div className="execution-detail-drawer">
              <ShieldCheck size={16} />
              <div>
                <b>
                  {selected.jobType} (<code>{selected.lifecycleState}</code>)
                </b>
                <small>
                  {selected.outcomeSummary ??
                    selected.cancellationReason ??
                    "Ready for inspection; governed approval policy active."}
                </small>
              </div>
            </div>
            <EvidenceBundlePanel
              locale={locale}
              status={selected.binance_evidence_status ?? "not_exercised"}
              bundles={selected.binance_evidence_bundles ?? []}
              isDemo={selected.isDemo}
            />
          </div>
        )}
      </section>
    </div>
  );
}
