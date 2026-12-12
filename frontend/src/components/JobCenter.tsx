import { useMemo, useState } from "react";
import {
  AlertTriangle,
  BriefcaseBusiness,
  CheckCircle2,
  ChevronRight,
  Code2,
  FileText,
  LockKeyhole,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Trash2,
} from "lucide-react";
import {
  JOB_OUTPUT_DESTINATIONS,
  SKILL_TO_JOB_TYPE,
  type Locale,
  type MarketScope,
  type MaJobEnvelope,
  type PreviewSimulationMode,
  type SkillId,
} from "../lib/maleContract";
import {
  buildMaJobEnvelope,
  parseSymbolList,
  validateJobDraftInput,
  type LocalJobDraft,
} from "../lib/previewWorkspace";
import PreviewStateBar from "./PreviewStateBar";

const copy = {
  en: {
    eyebrow: "OPERATIONS · JOB REQUEST",
    title: "Create an analysis job",
    intro:
      "Configure a read-only ma.job/v1 request, review validation rules, save local drafts, or test submission in Demo Simulation.",
    skill: "Analysis skill",
    market: "Market",
    assets: "Assets / symbols",
    interval: "Primary interval",
    window: "Analysis window",
    output: "Output format",
    auditScope: "Audit scope",
    auditProfile: "Audit profile",
    allSkills: "All four registered skills",
    fullAudit: "Full integrity & compatibility",
    packageAudit: "Package & manifest only",
    governanceAudit: "Runtime & governance only",
    notes: "Instructions / context",
    opening: "Opening Analysis",
    closing: "Closing Analysis",
    intraday: "Intraday Analysis",
    audit: "Skills Audit",
    spot: "Binance Spot",
    futures: "Binance USD-M Futures",
    session: "Current session",
    four: "Last 4 hours",
    twelve: "Last 12 hours",
    day: "Last 24 hours",
    previous: "Previous completed session",
    pdf: "PDF report",
    json: "Structured JSON evidence",
    both: "PDF + JSON evidence",
    placeholder: "Add optional analytical context (read-only)…",
    review: "Request configuration",
    request: "Request & ma.job/v1 preview",
    statusDraft: "Local browser draft · Not submitted",
    statusDemo: "Demo simulation active",
    selected: "Selected skill",
    jobType: "Protocol job_type",
    scope: "Request scope",
    destination: "Output destination",
    approvalGate: "Approval gate",
    approvalLocked: "Required (granted: false)",
    governance: "Execution governance",
    rule1: "Browser UI cannot execute Python modules, read local files, or bypass approval.",
    rule2: "Every submitted job enters awaiting_approval with approval.granted = false.",
    rule3: "Trading, order placement, and API credential entry are strictly prohibited.",
    save: "Save local draft",
    reset: "Reset form",
    ready: "Draft saved in browser memory only (not sent to Local Engine).",
    unavailable: "Submit unavailable (Disconnected)",
    pending: "Typed contract ready; live HTTP/IPC backend bridge pending.",
    simulateSubmit: "Simulate submit to Approvals (Demo)",
    simulatedOk: "Demo job queued in Approvals as awaiting_approval (granted: false).",
    goApprovals: "Open Approvals",
    assetsHint: "Comma-separated uppercase tickers. BTCUSDT and ETHUSDT are mandatory for market reports.",
    noExecution: "No live execution or filesystem write occurred from this browser view.",
    showContract: "Inspect ma.job/v1 contract JSON",
    hideContract: "Hide ma.job/v1 JSON",
    localDraftsTitle: "Saved browser drafts",
    localDraftsEmpty: "No local drafts saved yet.",
    loadDraft: "Load",
    deleteDraft: "Delete",
    errorBannerTitle: "Simulated backend rejection (Error state)",
    errorBannerCopy: "Cannot validate or enqueue job while backend adapter reports SERVICE_UNAVAILABLE.",
  },
  es: {
    eyebrow: "OPERACIONES · SOLICITUD DE TRABAJO",
    title: "Crear un trabajo de análisis",
    intro:
      "Configura una solicitud ma.job/v1 de solo lectura, revisa validaciones, guarda borradores locales o prueba el envío en Simulación Demo.",
    skill: "Skill de análisis",
    market: "Mercado",
    assets: "Activos / símbolos",
    interval: "Intervalo principal",
    window: "Ventana de análisis",
    output: "Formato de salida",
    auditScope: "Alcance de auditoría",
    auditProfile: "Perfil de auditoría",
    allSkills: "Las cuatro skills registradas",
    fullAudit: "Integridad y compatibilidad completa",
    packageAudit: "Solo paquete y manifiesto",
    governanceAudit: "Solo runtime y gobernanza",
    notes: "Instrucciones / contexto",
    opening: "Análisis de apertura",
    closing: "Análisis de cierre",
    intraday: "Análisis intradía",
    audit: "Auditoría de skills",
    spot: "Binance Spot",
    futures: "Binance USD-M Futuros",
    session: "Sesión actual",
    four: "Últimas 4 horas",
    twelve: "Últimas 12 horas",
    day: "Últimas 24 horas",
    previous: "Sesión completada anterior",
    pdf: "Informe PDF",
    json: "Evidencia JSON estructurada",
    both: "PDF + evidencia JSON",
    placeholder: "Agrega contexto analítico opcional (solo lectura)…",
    review: "Configuración de solicitud",
    request: "Resumen y contrato ma.job/v1",
    statusDraft: "Borrador local · No enviado",
    statusDemo: "Simulación demo activa",
    selected: "Skill seleccionada",
    jobType: "job_type del protocolo",
    scope: "Alcance",
    destination: "Destino de salida",
    approvalGate: "Puerta de aprobación",
    approvalLocked: "Obligatoria (granted: false)",
    governance: "Gobernanza de ejecución",
    rule1: "La interfaz web no ejecuta Python, no lee archivos locales ni omite aprobaciones.",
    rule2: "Toda solicitud enviada entra en awaiting_approval con approval.granted = false.",
    rule3: "Operar, enviar órdenes o ingresar API keys está estrictamente prohibido.",
    save: "Guardar borrador local",
    reset: "Restablecer",
    ready: "Borrador guardado solo en memoria del navegador (no enviado a Local Engine).",
    unavailable: "Envío no disponible (Desconectado)",
    pending: "Contrato tipado listo; puente HTTP/IPC al backend pendiente.",
    simulateSubmit: "Simular envío a Aprobaciones (Demo)",
    simulatedOk: "Trabajo demo enviado a Aprobaciones como awaiting_approval (granted: false).",
    goApprovals: "Ir a Aprobaciones",
    assetsHint: "Símbolos separados por coma. BTCUSDT y ETHUSDT son obligatorios para informes de mercado.",
    noExecution: "No se ejecutó ningún proceso ni se escribió en disco desde esta vista.",
    showContract: "Inspeccionar JSON ma.job/v1",
    hideContract: "Ocultar JSON ma.job/v1",
    localDraftsTitle: "Borradores guardados en el navegador",
    localDraftsEmpty: "No hay borradores locales guardados.",
    loadDraft: "Cargar",
    deleteDraft: "Eliminar",
    errorBannerTitle: "Rechazo simulado del backend (Estado de error)",
    errorBannerCopy: "No se puede validar ni encolar mientras el adaptador reporta SERVICE_UNAVAILABLE.",
  },
};

export default function JobCenter({
  locale,
  mode,
  onModeChange,
  drafts,
  onSaveDraft,
  onDeleteDraft,
  onSimulateSubmit,
  onNavigate,
}: {
  locale: Locale;
  mode: PreviewSimulationMode;
  onModeChange: (next: PreviewSimulationMode) => void;
  drafts: LocalJobDraft[];
  onSaveDraft: (envelope: MaJobEnvelope) => void;
  onDeleteDraft: (draftId: string) => void;
  onSimulateSubmit: (envelope: MaJobEnvelope) => void;
  onNavigate: (pageId: string) => void;
}) {
  const t = copy[locale];
  const [skill, setSkill] = useState<SkillId>("opening");
  const [market, setMarket] = useState<MarketScope>("spot");
  const [assets, setAssets] = useState("BTCUSDT, ETHUSDT");
  const [interval, setInterval] = useState("1h");
  const [window, setWindow] = useState("previous");
  const [output, setOutput] = useState<"pdf" | "json" | "pdf+json">("pdf+json");
  const [auditScope, setAuditScope] = useState<"all" | SkillId>("all");
  const [auditProfile, setAuditProfile] = useState<"full" | "package" | "governance">("full");
  const [notes, setNotes] = useState("");
  const [notice, setNotice] = useState<string | null>(null);
  const [submittedDemo, setSubmittedDemo] = useState(false);
  const [showJson, setShowJson] = useState(false);

  const skillNames: Record<SkillId, string> = {
    opening: t.opening,
    closing: t.closing,
    intraday: t.intraday,
    audit: t.audit,
  };
  const windowLabels: Record<string, string> = {
    previous: t.previous,
    session: t.session,
    "4h": t.four,
    "12h": t.twelve,
    "24h": t.day,
  };

  const assetList = useMemo(() => parseSymbolList(assets), [assets]);
  const validationIssues = useMemo(
    () => validateJobDraftInput(skill, assets),
    [skill, assets],
  );
  const hasBlockingSymbolError = useMemo(
    () => skill !== "audit" && assetList.length === 0,
    [skill, assetList.length],
  );

  const jobType = SKILL_TO_JOB_TYPE[skill];
  const destination = JOB_OUTPUT_DESTINATIONS[jobType];

  const previewEnvelope = useMemo(
    () =>
      buildMaJobEnvelope(
        {
          skillId: skill,
          jobType,
          requestedBy: "user",
          outputFormat: output,
          parameters:
            skill === "audit"
              ? {
                  auditScope,
                  auditProfile,
                  notes: notes.trim() || undefined,
                }
              : {
                  market,
                  symbols: assetList,
                  interval,
                  window,
                  notes: notes.trim() || undefined,
                },
        },
        { isDemo: mode === "demo", lifecycleState: "draft_local" },
      ),
    [skill, jobType, output, auditScope, auditProfile, notes, market, assetList, interval, window, mode],
  );

  const reset = () => {
    setSkill("opening");
    setMarket("spot");
    setAssets("BTCUSDT, ETHUSDT");
    setInterval("1h");
    setWindow("previous");
    setOutput("pdf+json");
    setAuditScope("all");
    setAuditProfile("full");
    setNotes("");
    setNotice(null);
    setSubmittedDemo(false);
  };

  const handleSaveDraft = () => {
    onSaveDraft(previewEnvelope);
    setNotice(t.ready);
    setSubmittedDemo(false);
  };

  const handleSimulateSubmit = () => {
    if (mode !== "demo" || hasBlockingSymbolError) return;
    onSimulateSubmit({
      ...previewEnvelope,
      lifecycleState: "awaiting_approval",
      approval: { required: true, granted: false },
      isDemo: true,
    });
    setNotice(t.simulatedOk);
    setSubmittedDemo(true);
  };

  const handleLoadDraft = (draft: LocalJobDraft) => {
    const env = draft.envelope;
    setSkill(env.skillId);
    if (env.skillId === "audit") {
      setAuditScope(env.parameters.auditScope ?? "all");
      setAuditProfile(env.parameters.auditProfile ?? "full");
    } else {
      setMarket(env.parameters.market ?? "spot");
      setAssets((env.parameters.symbols ?? ["BTCUSDT", "ETHUSDT"]).join(", "));
      setInterval(env.parameters.interval ?? "1h");
      setWindow(env.parameters.window ?? "previous");
    }
    setOutput(env.output.format);
    setNotes(env.parameters.notes ?? "");
    setNotice(null);
    setSubmittedDemo(false);
  };

  return (
    <div className="job-center-workspace">
      <PreviewStateBar locale={locale} mode={mode} onModeChange={onModeChange} />

      <section className="job-center-intro">
        <div>
          <span className="section-kicker">{t.eyebrow}</span>
          <h2>{t.title}</h2>
          <p>{t.intro}</p>
        </div>
        <span className={`job-preview-state ${mode === "demo" ? "is-demo" : ""}`}>
          <span /> {mode === "demo" ? t.statusDemo : t.statusDraft}
        </span>
      </section>

      {mode === "error" && (
        <div className="ops-error-banner" role="alert">
          <AlertTriangle size={18} />
          <div>
            <b>{t.errorBannerTitle}</b>
            <small>{t.errorBannerCopy}</small>
          </div>
          <button type="button" className="secondary-button" onClick={() => onModeChange("disconnected")}>
            {t.reset}
          </button>
        </div>
      )}

      <div className="job-center-grid">
        <section className="panel job-request-panel">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">01 · CONFIGURATION</span>
              <h2>{t.review}</h2>
            </div>
            <BriefcaseBusiness size={19} />
          </div>

          <div className="job-form-grid">
            <label className="job-field job-field-wide">
              <span>{t.skill}</span>
              <select
                value={skill}
                onChange={(e) => {
                  setSkill(e.target.value as SkillId);
                  setNotice(null);
                  setSubmittedDemo(false);
                }}
              >
                <option value="opening">{t.opening}</option>
                <option value="closing">{t.closing}</option>
                <option value="intraday">{t.intraday}</option>
                <option value="audit">{t.audit}</option>
              </select>
            </label>

            {skill === "audit" ? (
              <>
                <label className="job-field">
                  <span>{t.auditScope}</span>
                  <select
                    value={auditScope}
                    onChange={(e) => setAuditScope(e.target.value as "all" | SkillId)}
                  >
                    <option value="all">{t.allSkills}</option>
                    <option value="opening">{t.opening}</option>
                    <option value="closing">{t.closing}</option>
                    <option value="intraday">{t.intraday}</option>
                    <option value="audit">{t.audit}</option>
                  </select>
                </label>
                <label className="job-field">
                  <span>{t.auditProfile}</span>
                  <select
                    value={auditProfile}
                    onChange={(e) =>
                      setAuditProfile(e.target.value as "full" | "package" | "governance")
                    }
                  >
                    <option value="full">{t.fullAudit}</option>
                    <option value="package">{t.packageAudit}</option>
                    <option value="governance">{t.governanceAudit}</option>
                  </select>
                </label>
              </>
            ) : (
              <>
                <label className="job-field">
                  <span>{t.market}</span>
                  <select
                    value={market}
                    onChange={(e) => setMarket(e.target.value as MarketScope)}
                  >
                    <option value="spot">{t.spot}</option>
                    <option value="usdm">{t.futures}</option>
                  </select>
                </label>
                <label className="job-field">
                  <span>{t.interval}</span>
                  <select value={interval} onChange={(e) => setInterval(e.target.value)}>
                    <option>1m</option>
                    <option>5m</option>
                    <option>15m</option>
                    <option>1h</option>
                    <option>4h</option>
                    <option>1d</option>
                  </select>
                </label>
                <label className="job-field job-field-wide">
                  <span>{t.assets}</span>
                  <input
                    value={assets}
                    onChange={(e) => {
                      setAssets(e.target.value);
                      setNotice(null);
                    }}
                    aria-invalid={hasBlockingSymbolError}
                  />
                  <small>{t.assetsHint}</small>
                </label>
                <label className="job-field">
                  <span>{t.window}</span>
                  <select value={window} onChange={(e) => setWindow(e.target.value)}>
                    <option value="previous">{t.previous}</option>
                    <option value="session">{t.session}</option>
                    <option value="4h">{t.four}</option>
                    <option value="12h">{t.twelve}</option>
                    <option value="24h">{t.day}</option>
                  </select>
                </label>
              </>
            )}

            <label className={`job-field ${skill === "audit" ? "job-field-wide" : ""}`}>
              <span>{t.output}</span>
              <select
                value={output}
                onChange={(e) =>
                  setOutput(e.target.value as "pdf" | "json" | "pdf+json")
                }
              >
                <option value="pdf">{t.pdf}</option>
                <option value="json">{t.json}</option>
                <option value="pdf+json">{t.both}</option>
              </select>
            </label>

            <label className="job-field job-field-wide">
              <span>{t.notes}</span>
              <textarea
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder={t.placeholder}
                rows={3}
              />
            </label>
          </div>

          {validationIssues.length > 0 && (
            <div className="job-validation-box" role="status" aria-live="polite">
              {validationIssues.map((issue, index) => (
                <p key={index}>
                  <AlertTriangle size={14} />
                  <span>{locale === "es" ? issue.messageEs : issue.messageEn}</span>
                </p>
              ))}
            </div>
          )}

          <div className="job-form-actions">
            <button type="button" className="secondary-button" onClick={reset}>
              <RotateCcw size={15} />
              {t.reset}
            </button>
            <button
              type="button"
              className="primary-button"
              onClick={handleSaveDraft}
              disabled={hasBlockingSymbolError}
            >
              <CheckCircle2 size={15} />
              {t.save}
            </button>
          </div>

          {notice && (
            <div className="job-saved-notice" role="status" aria-live="polite">
              <CheckCircle2 size={15} />
              <span>{notice}</span>
              {submittedDemo && (
                <button
                  type="button"
                  className="text-button"
                  onClick={() => onNavigate("approvals")}
                >
                  {t.goApprovals} <ChevronRight size={14} />
                </button>
              )}
            </div>
          )}

          <div className="job-drafts-section">
            <div className="job-drafts-head">
              <h3>{t.localDraftsTitle}</h3>
              <span>{drafts.length}</span>
            </div>
            {drafts.length === 0 ? (
              <p className="job-drafts-empty">{t.localDraftsEmpty}</p>
            ) : (
              <ul className="job-drafts-list">
                {drafts.map((item) => (
                  <li key={item.draftId}>
                    <div>
                      <b>{skillNames[item.envelope.skillId]}</b>
                      <small>
                        <code>{item.envelope.jobType}</code> ·{" "}
                        {item.envelope.skillId === "audit"
                          ? item.envelope.parameters.auditScope
                          : (item.envelope.parameters.symbols ?? []).join(", ")}
                      </small>
                    </div>
                    <div className="job-drafts-btns">
                      <button
                        type="button"
                        className="secondary-button"
                        onClick={() => handleLoadDraft(item)}
                      >
                        {t.loadDraft}
                      </button>
                      <button
                        type="button"
                        className="icon-button"
                        aria-label={`${t.deleteDraft} ${item.envelope.jobType}`}
                        onClick={() => onDeleteDraft(item.draftId)}
                      >
                        <Trash2 size={15} />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>

        <aside className="job-request-side">
          <section className="panel job-summary-panel">
            <div className="panel-heading">
              <div>
                <span className="section-kicker">02 · CONTRACT PREVIEW</span>
                <h2>{t.request}</h2>
              </div>
              <FileText size={18} />
            </div>
            <div className="job-summary-status">
              <span className="job-status-dot" />
              <b>{mode === "demo" ? t.statusDemo : t.statusDraft}</b>
            </div>
            <dl>
              <div>
                <dt>{t.selected}</dt>
                <dd>{skillNames[skill]}</dd>
              </div>
              <div>
                <dt>{t.jobType}</dt>
                <dd>
                  <code>{jobType}</code>
                </dd>
              </div>
              <div>
                <dt>{t.scope}</dt>
                <dd>
                  {skill === "audit"
                    ? `${auditScope} (${auditProfile})`
                    : `${market === "spot" ? t.spot : t.futures} · ${assetList.length ? assetList.join(", ") : "—"} · ${interval} · ${windowLabels[window]}`}
                </dd>
              </div>
              <div>
                <dt>{t.destination}</dt>
                <dd>
                  <code>{destination}</code> ({output === "pdf" ? t.pdf : output === "json" ? t.json : t.both})
                </dd>
              </div>
              <div>
                <dt>{t.approvalGate}</dt>
                <dd>{t.approvalLocked}</dd>
              </div>
            </dl>
            <button
              type="button"
              className="secondary-button job-json-toggle"
              aria-expanded={showJson}
              onClick={() => setShowJson((prev) => !prev)}
            >
              <Code2 size={14} />
              {showJson ? t.hideContract : t.showContract}
            </button>
            {showJson && (
              <pre className="contract-json-preview">
                {JSON.stringify(previewEnvelope, null, 2)}
              </pre>
            )}
          </section>

          <section className="panel job-governance-panel">
            <div className="panel-heading">
              <div>
                <span className="section-kicker">03 · GOVERNANCE</span>
                <h2>{t.governance}</h2>
              </div>
              <ShieldCheck size={18} />
            </div>
            <p>
              <LockKeyhole size={15} />
              {t.rule1}
            </p>
            <p>
              <LockKeyhole size={15} />
              {t.rule2}
            </p>
            <p>
              <LockKeyhole size={15} />
              {t.rule3}
            </p>

            {mode === "demo" ? (
              <button
                type="button"
                className="primary-button job-demo-submit"
                disabled={hasBlockingSymbolError}
                onClick={handleSimulateSubmit}
              >
                <Sparkles size={15} />
                {t.simulateSubmit}
                <ChevronRight size={15} />
              </button>
            ) : (
              <button type="button" className="job-submit-disabled" disabled>
                <LockKeyhole size={15} />
                {t.unavailable}
                <ChevronRight size={15} />
              </button>
            )}
            <small>{t.pending}</small>
          </section>
        </aside>
      </div>

      <div className="job-center-footnote">
        <ShieldCheck size={15} />
        {t.noExecution}
      </div>
    </div>
  );
}
