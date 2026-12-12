import { useMemo, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardCheck,
  Clock3,
  FileCheck2,
  Loader2,
  LockKeyhole,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import type {
  ApprovalAuditRecord,
  ApprovalDecisionInput,
  Locale,
  MaJobEnvelope,
  PreviewSimulationMode,
} from "../lib/maleContract";
import PreviewStateBar from "./PreviewStateBar";
import EvidenceBundlePanel from "./EvidenceBundlePanel";

type ApprovalFilter = "pending" | "approved" | "rejected";

const copy = {
  en: {
    eyebrow: "OPERATIONS · GOVERNANCE",
    title: "Approval queue",
    intro:
      "Review and authorize analysis jobs before the Local Engine is allowed to validate and execute them.",
    preview: "PREVIEW · BACKEND NOT CONNECTED",
    demoTag: "DEMO SIMULATION · NOT LIVE BACKEND",
    pending: "Pending",
    approved: "Approved",
    rejected: "Rejected",
    inbox: "Approval inbox",
    recordsUnavailable: "Records: unavailable (—)",
    recordsEmpty: "Confirmed records: 0",
    recordsDemo: "Demo simulation records",
    emptyTitle: "No approval records available",
    emptyPending:
      "The Local Engine has not supplied a pending approval queue. When connected via the typed backend adapter, requests requiring your authorization will appear here.",
    emptyConnected: "The backend adapter confirmed zero records in this queue.",
    emptyApproved: "No approved requests are present in this view.",
    emptyRejected: "No rejected requests are present in this view.",
    loadingTitle: "Loading approval queue…",
    loadingCopy: "Awaiting response from MaleBackendAdapter.listJobs().",
    errorTitle: "Unable to load approval queue",
    errorCopy:
      "Simulated backend error (BACKEND_TIMEOUT). Retry or return to Disconnected preview.",
    retry: "Retry",
    noDecision: "Approval decisions are unavailable while disconnected",
    policy: "Approval policy",
    policyIntro:
      "Explicit human authorization is required before any governed job can proceed.",
    review: "Review the request",
    reviewText:
      "Inspect the requested skill, market scope, parameters, output destination, and evidence bundle.",
    risk: "Assess the risk",
    riskText:
      "Confirm the request respects read-only permissions and does not attempt account mutation or order placement.",
    record: "Record the decision",
    recordText:
      "Persist the decision with reviewer identity, UTC timestamp, and mandatory rationale.",
    boundary: "Execution boundary",
    boundaryText:
      "Approval only transitions an eligible job to validated. Execution remains a separate explicit step and never places exchange orders.",
    audit: "Decision audit trail",
    auditEmpty: "No approval decisions recorded",
    auditText:
      "Decision history will appear once the Local Engine returns persisted approval events (or when recorded in Demo Simulation).",
    unavailable: "Backend connection required",
    unavailableText:
      "This interface is not connected to the Local Engine. No request can be approved, rejected, or executed outside Demo Simulation.",
    pendingHelp: "Requests awaiting explicit authorization",
    approvedHelp: "Authorized requests (validated / completed)",
    rejectedHelp: "Requests declined by a reviewer",
    inspectTitle: "Selected request review",
    selectPrompt: "Select a request from the list above to inspect parameters and record a decision.",
    reviewerLabel: "Reviewer identity (required)",
    reviewerPlaceholder: "e.g. Workspace Owner",
    rationaleLabel: "Decision rationale (required)",
    rationalePlaceholder: "Document why this request is approved or rejected…",
    confirmReadOnlyLabel:
      "I confirm this job is read-only and does not place trades or access exchange credentials.",
    approveAction: "Approve job (Demo)",
    rejectAction: "Reject job (Demo)",
    alreadyDecided: "This request already has a recorded decision.",
    evidenceLabel: "Binance evidence bundle",
    evidencePending: "No evidence bundle attached yet (pending acquisition).",
    decisionRecorded: "Recorded demo decision for",
  },
  es: {
    eyebrow: "OPERACIONES · GOBERNANZA",
    title: "Cola de aprobaciones",
    intro:
      "Revisa y autoriza los trabajos de análisis antes de permitir que Local Engine los valide y ejecute.",
    preview: "VISTA PREVIA · BACKEND NO CONECTADO",
    demoTag: "SIMULACIÓN DEMO · SIN BACKEND REAL",
    pending: "Pendientes",
    approved: "Aprobadas",
    rejected: "Rechazadas",
    inbox: "Bandeja de aprobaciones",
    recordsUnavailable: "Registros: no disponibles (—)",
    recordsEmpty: "Registros confirmados: 0",
    recordsDemo: "Registros de simulación demo",
    emptyTitle: "No hay registros de aprobación disponibles",
    emptyPending:
      "Local Engine todavía no ha proporcionado una cola pendiente. Al conectarse mediante el adaptador tipado, aparecerán aquí las solicitudes que requieren autorización.",
    emptyConnected: "El adaptador backend confirmó cero registros en esta cola.",
    emptyApproved: "No hay solicitudes aprobadas en esta vista.",
    emptyRejected: "No hay solicitudes rechazadas en esta vista.",
    loadingTitle: "Cargando cola de aprobaciones…",
    loadingCopy: "Esperando respuesta de MaleBackendAdapter.listJobs().",
    errorTitle: "No se pudo cargar la cola de aprobaciones",
    errorCopy:
      "Error simulado del backend (BACKEND_TIMEOUT). Reintenta o vuelve a Desconectado.",
    retry: "Reintentar",
    noDecision: "Las decisiones no están disponibles sin conexión",
    policy: "Política de aprobación",
    policyIntro:
      "La autorización humana explícita es obligatoria antes de que un trabajo gobernado pueda continuar.",
    review: "Revisar la solicitud",
    reviewText:
      "Inspecciona la skill solicitada, alcance de mercado, parámetros, destino y paquete de evidencia.",
    risk: "Evaluar el riesgo",
    riskText:
      "Confirma que la solicitud respete permisos de solo lectura y no intente operar ni modificar cuentas.",
    record: "Registrar la decisión",
    recordText:
      "Persiste la decisión con identidad del revisor, marca UTC y justificación obligatoria.",
    boundary: "Límite de ejecución",
    boundaryText:
      "Aprobar solo pasa el trabajo elegible a validated. La ejecución es un paso separado y nunca envía órdenes al exchange.",
    audit: "Registro de auditoría",
    auditEmpty: "No hay decisiones de aprobación registradas",
    auditText:
      "El historial aparecerá cuando Local Engine devuelva eventos persistidos (o al registrar decisiones en Simulación Demo).",
    unavailable: "Se requiere conexión con el backend",
    unavailableText:
      "Esta interfaz no está conectada a Local Engine. No se puede aprobar, rechazar ni ejecutar fuera de Simulación Demo.",
    pendingHelp: "Solicitudes esperando autorización explícita",
    approvedHelp: "Solicitudes autorizadas (validadas / completadas)",
    rejectedHelp: "Solicitudes rechazadas por un revisor",
    inspectTitle: "Revisión de solicitud seleccionada",
    selectPrompt: "Selecciona una solicitud arriba para inspeccionar parámetros y registrar tu decisión.",
    reviewerLabel: "Identidad del revisor (obligatorio)",
    reviewerPlaceholder: "Ej. Propietario del espacio",
    rationaleLabel: "Justificación de la decisión (obligatorio)",
    rationalePlaceholder: "Documenta por qué se aprueba o rechaza esta solicitud…",
    confirmReadOnlyLabel:
      "Confirmo que este trabajo es de solo lectura y no coloca órdenes ni accede a credenciales.",
    approveAction: "Aprobar trabajo (Demo)",
    rejectAction: "Rechazar trabajo (Demo)",
    alreadyDecided: "Esta solicitud ya tiene una decisión registrada.",
    evidenceLabel: "Paquete de evidencia Binance",
    evidencePending: "Sin paquete de evidencia adjunto aún (pendiente de adquisición).",
    decisionRecorded: "Decisión demo registrada para",
  },
};

export default function Approvals({
  locale,
  mode,
  onModeChange,
  jobs,
  auditEvents,
  onDecideDemo,
}: {
  locale: Locale;
  mode: PreviewSimulationMode;
  onModeChange: (next: PreviewSimulationMode) => void;
  jobs: MaJobEnvelope[];
  auditEvents: ApprovalAuditRecord[];
  onDecideDemo: (input: ApprovalDecisionInput) => void;
}) {
  const t = copy[locale];
  const [filter, setFilter] = useState<ApprovalFilter>("pending");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [reviewer, setReviewer] = useState("Workspace Owner");
  const [rationale, setRationale] = useState("");
  const [confirmedReadOnly, setConfirmedReadOnly] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);

  const pendingJobs = useMemo(
    () => jobs.filter((j) => j.lifecycleState === "awaiting_approval"),
    [jobs],
  );
  const approvedJobs = useMemo(
    () =>
      jobs.filter(
        (j) =>
          j.approval.granted &&
          ["validated", "running", "completed", "failed"].includes(j.lifecycleState),
      ),
    [jobs],
  );
  const rejectedJobs = useMemo(
    () => jobs.filter((j) => j.lifecycleState === "cancelled"),
    [jobs],
  );

  const bucketMap: Record<ApprovalFilter, MaJobEnvelope[]> = {
    pending: pendingJobs,
    approved: approvedJobs,
    rejected: rejectedJobs,
  };
  const visibleJobs = mode === "demo" ? bucketMap[filter] : [];
  const selectedJob =
    visibleJobs.find((j) => j.jobId === selectedId) ?? visibleJobs[0] ?? null;

  const countDisplay = (key: ApprovalFilter): string => {
    if (mode === "demo") return String(bucketMap[key].length).padStart(2, "0");
    if (mode === "empty") return "00";
    return "—";
  };

  const canDecide =
    mode === "demo" &&
    selectedJob?.lifecycleState === "awaiting_approval" &&
    reviewer.trim().length > 0 &&
    rationale.trim().length > 0 &&
    confirmedReadOnly;

  const submitDecision = (decision: "approve" | "reject") => {
    if (!selectedJob || !canDecide) return;
    onDecideDemo({
      jobId: selectedJob.jobId,
      decision,
      reviewer,
      rationale,
      confirmedReadOnly,
    });
    setFeedback(`${t.decisionRecorded} ${selectedJob.jobType}`);
    setRationale("");
    setConfirmedReadOnly(false);
  };

  const help = {
    pending: t.pendingHelp,
    approved: t.approvedHelp,
    rejected: t.rejectedHelp,
  };
  const empty = {
    pending: mode === "empty" ? t.emptyConnected : t.emptyPending,
    approved: mode === "empty" ? t.emptyConnected : t.emptyApproved,
    rejected: mode === "empty" ? t.emptyConnected : t.emptyRejected,
  };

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
          {mode === "demo" ? t.demoTag : t.preview}
        </span>
      </section>

      <section className="approvals-summary-grid">
        {(["pending", "approved", "rejected"] as ApprovalFilter[]).map((key) => (
          <article className="panel approvals-summary-card" key={key}>
            <span>{t[key]}</span>
            <strong>{countDisplay(key)}</strong>
            <small>{help[key]}</small>
          </article>
        ))}
      </section>

      <section className="panel approvals-inbox">
        <div className="panel-heading">
          <div>
            <span className="section-kicker">01 · REVIEW WORKFLOW</span>
            <h2>{t.inbox}</h2>
          </div>
          <span className="approvals-record-count">
            {mode === "demo"
              ? `${t.recordsDemo}: ${jobs.length}`
              : mode === "empty"
                ? t.recordsEmpty
                : t.recordsUnavailable}
          </span>
        </div>

        <div className="approvals-filter-tabs" role="tablist" aria-label={t.inbox}>
          {(["pending", "approved", "rejected"] as ApprovalFilter[]).map((key) => (
            <button
              key={key}
              type="button"
              role="tab"
              aria-selected={filter === key}
              className={filter === key ? "active" : ""}
              onClick={() => {
                setFilter(key);
                setSelectedId(null);
              }}
            >
              {t[key]} ({countDisplay(key)})
            </button>
          ))}
        </div>

        {mode === "loading" ? (
          <div className="approvals-empty-state" role="status" aria-live="polite">
            <span className="approvals-empty-icon">
              <Loader2 size={24} className="spin" />
            </span>
            <b>{t.loadingTitle}</b>
            <p>{t.loadingCopy}</p>
          </div>
        ) : mode === "error" ? (
          <div className="approvals-empty-state is-error" role="alert">
            <span className="approvals-empty-icon">
              <AlertTriangle size={24} />
            </span>
            <b>{t.errorTitle}</b>
            <p>{t.errorCopy}</p>
            <button
              type="button"
              className="secondary-button"
              onClick={() => onModeChange("disconnected")}
            >
              {t.retry}
            </button>
          </div>
        ) : visibleJobs.length === 0 ? (
          <>
            <div className="approvals-empty-state">
              <span className="approvals-empty-icon">
                <ClipboardCheck size={25} />
              </span>
              <b>{t.emptyTitle}</b>
              <p>{empty[filter]}</p>
              <small>{help[filter]}</small>
            </div>
            <div className="approvals-disabled-actions">
              <span>
                <LockKeyhole size={15} />
                {t.noDecision}
              </span>
              <div>
                <button type="button" disabled>
                  <CheckCircle2 size={14} />
                  {t.approved}
                </button>
                <button type="button" disabled>
                  <ShieldAlert size={14} />
                  {t.rejected}
                </button>
              </div>
            </div>
          </>
        ) : (
          <div className="approvals-demo-grid">
            <div className="approvals-queue-list" role="listbox" aria-label={t.inbox}>
              {visibleJobs.map((job) => (
                <button
                  key={job.jobId}
                  type="button"
                  role="option"
                  aria-selected={selectedJob?.jobId === job.jobId}
                  className={`approvals-queue-item ${
                    selectedJob?.jobId === job.jobId ? "selected" : ""
                  }`}
                  onClick={() => {
                    setSelectedId(job.jobId);
                    setFeedback(null);
                  }}
                >
                  <div className="approvals-queue-item-top">
                    <b>{job.jobType}</b>
                    <span className="demo-pill">DEMO</span>
                  </div>
                  <small>
                    <code>{job.jobId.slice(0, 18)}…</code> · {job.createdAtUtc}
                  </small>
                  <small>
                    {job.skillId === "audit"
                      ? `Scope: ${job.parameters.auditScope ?? "all"}`
                      : `${(job.parameters.market ?? "spot").toUpperCase()} · ${(job.parameters.symbols ?? []).join(", ")}`}
                  </small>
                </button>
              ))}
            </div>

            {selectedJob ? (
              <div className="approvals-inspector">
                <div className="approvals-inspector-head">
                  <div>
                    <span className="section-kicker">{t.inspectTitle}</span>
                    <h3>{selectedJob.jobType}</h3>
                  </div>
                  <span className="demo-pill">DEMO · {selectedJob.lifecycleState}</span>
                </div>

                <dl className="approvals-meta-list">
                  <div>
                    <dt>Job ID</dt>
                    <dd>
                      <code>{selectedJob.jobId}</code>
                    </dd>
                  </div>
                  <div>
                    <dt>Schema / Requester</dt>
                    <dd>
                      <code>{selectedJob.schema}</code> · {selectedJob.requestedBy}
                    </dd>
                  </div>
                  <div>
                    <dt>Output</dt>
                    <dd>
                      <code>
                        {selectedJob.output.format} → {selectedJob.output.directory}
                      </code>
                    </dd>
                  </div>
                  <div>
                    <dt>{t.evidenceLabel}</dt>
                    <dd>
                      <code>
                        {selectedJob.binance_evidence_status ?? "not_exercised"}
                      </code>
                      {selectedJob.binance_evidence_bundles?.some((b) => b.path_escape) && (
                        <span className="ev-inline-escape"> · CRITICAL: path_escape</span>
                      )}
                    </dd>
                  </div>
                </dl>

                <EvidenceBundlePanel
                  locale={locale}
                  status={selectedJob.binance_evidence_status ?? "not_exercised"}
                  bundles={selectedJob.binance_evidence_bundles ?? []}
                  isDemo={selectedJob.isDemo}
                />

                {selectedJob.lifecycleState === "awaiting_approval" ? (
                  <div className="approvals-decision-form">
                    <label className="job-field">
                      <span>{t.reviewerLabel}</span>
                      <input
                        value={reviewer}
                        onChange={(e) => setReviewer(e.target.value)}
                        placeholder={t.reviewerPlaceholder}
                      />
                    </label>
                    <label className="job-field">
                      <span>{t.rationaleLabel}</span>
                      <textarea
                        rows={2}
                        value={rationale}
                        onChange={(e) => setRationale(e.target.value)}
                        placeholder={t.rationalePlaceholder}
                      />
                    </label>
                    <label className="approvals-checkbox">
                      <input
                        type="checkbox"
                        checked={confirmedReadOnly}
                        onChange={(e) => setConfirmedReadOnly(e.target.checked)}
                      />
                      <span>{t.confirmReadOnlyLabel}</span>
                    </label>
                    <div className="approvals-decision-buttons">
                      <button
                        type="button"
                        className="primary-button"
                        disabled={!canDecide}
                        onClick={() => submitDecision("approve")}
                      >
                        <CheckCircle2 size={15} />
                        {t.approveAction}
                      </button>
                      <button
                        type="button"
                        className="danger-quiet-button"
                        disabled={!canDecide}
                        onClick={() => submitDecision("reject")}
                      >
                        <ShieldAlert size={15} />
                        {t.rejectAction}
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="approvals-decided-note">
                    <ShieldCheck size={16} />
                    <div>
                      <b>{t.alreadyDecided}</b>
                      <small>
                        {selectedJob.approval.reviewer ?? "—"}:{" "}
                        {selectedJob.approval.rationale ?? selectedJob.cancellationReason ?? "—"}
                      </small>
                    </div>
                  </div>
                )}

                {feedback && (
                  <p className="job-saved-notice" role="status" aria-live="polite">
                    <CheckCircle2 size={15} /> {feedback}
                  </p>
                )}
              </div>
            ) : (
              <p className="approvals-select-hint">{t.selectPrompt}</p>
            )}
          </div>
        )}
      </section>

      <div className="approvals-lower-grid">
        <section className="panel approvals-policy">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">02 · GOVERNANCE</span>
              <h2>{t.policy}</h2>
            </div>
            <ShieldCheck size={19} />
          </div>
          <p className="approvals-panel-intro">{t.policyIntro}</p>
          <div className="approvals-policy-list">
            <article>
              <span>01</span>
              <div>
                <b>{t.review}</b>
                <p>{t.reviewText}</p>
              </div>
            </article>
            <article>
              <span>02</span>
              <div>
                <b>{t.risk}</b>
                <p>{t.riskText}</p>
              </div>
            </article>
            <article>
              <span>03</span>
              <div>
                <b>{t.record}</b>
                <p>{t.recordText}</p>
              </div>
            </article>
          </div>
          <div className="approvals-boundary">
            <LockKeyhole size={16} />
            <div>
              <b>{t.boundary}</b>
              <p>{t.boundaryText}</p>
            </div>
          </div>
        </section>

        <section className="panel approvals-audit">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">03 · TRACEABILITY</span>
              <h2>{t.audit}</h2>
            </div>
            <FileCheck2 size={19} />
          </div>

          {mode === "demo" && auditEvents.length > 0 ? (
            <ul className="approvals-audit-list">
              {auditEvents.map((evt) => (
                <li key={evt.eventId}>
                  <div>
                    <span className={`audit-badge ${evt.action}`}>{evt.action.toUpperCase()}</span>
                    <b>{evt.jobType}</b>
                    <span className="demo-pill">DEMO</span>
                  </div>
                  <p>{evt.rationale}</p>
                  <small>
                    {evt.reviewer} · {evt.recordedAtUtc} · <code>{evt.jobId.slice(0, 12)}…</code>
                  </small>
                </li>
              ))}
            </ul>
          ) : (
            <div className="approvals-audit-empty">
              <Clock3 size={22} />
              <b>{t.auditEmpty}</b>
              <p>{t.auditText}</p>
            </div>
          )}

          <div className="approvals-connection-note">
            <span className="engine-pulse" />
            <span>
              <b>{t.unavailable}</b>
              <small>{t.unavailableText}</small>
            </span>
          </div>
        </section>
      </div>
    </div>
  );
}
