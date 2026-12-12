import { AlertTriangle, CheckCircle2, FileWarning, ShieldAlert, ShieldCheck } from "lucide-react";
import type {
  BinanceEvidenceBundleAudit,
  BinanceEvidenceStatus,
  Locale,
} from "../lib/maleContract";

const copy = {
  en: {
    summaryLabel: "Binance Evidence Audit Status",
    passed: "Passed (Integrity & metadata verified)",
    failed: "Failed (Audit findings or security alert)",
    notExercised: "Not exercised (No evidence bundle found)",
    bundleCount: "Bundles",
    notExercisedCount: "— (No bundle found)",
    demoTag: "DEMO PAYLOAD · NOT FROM LOCAL ENGINE",
    pathEscapeTitle: "CRITICAL SECURITY FINDING: PATH ESCAPE DETECTED",
    pathEscapeBody:
      "path_escape is true. This bundle reference attempts to escape the allowed workspace evidence boundary and must be rejected.",
    integrityLabel: "Bundle integrity (status)",
    completenessLabel: "Market data completeness (data_status)",
    sourceLabel: "Source",
    symbolsLabel: "Symbols checked",
    intervalLabel: "Market / Interval",
    schemasLabel: "Manifest / Snapshot schemas",
    timestampsLabel: "Generated / Persisted / Binance UTC",
    sizeLabel: "Snapshot size",
    windowLabel: "Window",
    hashesLabel: "SHA-256 (Snapshot / Manifest)",
    findingsLabel: "Audit findings",
    noFindings: "No integrity findings reported.",
    nullVal: "Not reported (null)",
  },
  es: {
    summaryLabel: "Estado de auditoría de evidencia Binance",
    passed: "Aprobado (Integridad y metadatos verificados)",
    failed: "Fallido (Hallazgos de auditoría o alerta de seguridad)",
    notExercised: "No ejercido (No se encontró ningún paquete de evidencia)",
    bundleCount: "Paquetes",
    notExercisedCount: "— (Sin paquetes encontrados)",
    demoTag: "EJEMPLO DEMO · NO PROVIENE DE LOCAL ENGINE",
    pathEscapeTitle: "HALLAZGO CRÍTICO DE SEGURIDAD: ESCAPE DE RUTA DETECTADO",
    pathEscapeBody:
      "path_escape es true. Este paquete intenta salir del directorio de evidencia permitido y debe rechazarse.",
    integrityLabel: "Integridad del paquete (status)",
    completenessLabel: "Completitud de datos (data_status)",
    sourceLabel: "Fuente",
    symbolsLabel: "Símbolos verificados",
    intervalLabel: "Mercado / Intervalo",
    schemasLabel: "Esquemas Manifest / Snapshot",
    timestampsLabel: "Generado / Persistido / Binance UTC",
    sizeLabel: "Tamaño del snapshot",
    windowLabel: "Ventana",
    hashesLabel: "SHA-256 (Snapshot / Manifest)",
    findingsLabel: "Hallazgos de auditoría",
    noFindings: "Sin hallazgos de integridad reportados.",
    nullVal: "No reportado (null)",
  },
};

export default function EvidenceBundlePanel({
  locale,
  status,
  bundles,
  isDemo,
}: {
  locale: Locale;
  status: BinanceEvidenceStatus;
  bundles: BinanceEvidenceBundleAudit[];
  isDemo: boolean;
}) {
  const t = copy[locale];
  const statusText =
    status === "passed"
      ? t.passed
      : status === "failed"
        ? t.failed
        : t.notExercised;

  return (
    <div className={`evidence-audit-panel status-${status}`}>
      <div className="evidence-audit-header">
        <div className="evidence-audit-status-row">
          {status === "passed" ? (
            <ShieldCheck size={16} className="ev-icon-pass" />
          ) : status === "failed" ? (
            <ShieldAlert size={16} className="ev-icon-fail" />
          ) : (
            <FileWarning size={16} className="ev-icon-muted" />
          )}
          <div>
            <b>
              {t.summaryLabel}: <code>{status}</code>
            </b>
            <small>{statusText}</small>
          </div>
        </div>
        <div className="evidence-audit-meta-tags">
          {isDemo && <span className="demo-pill">{t.demoTag}</span>}
          <span className="evidence-count-chip">
            {t.bundleCount}:{" "}
            {status === "not_exercised" ? t.notExercisedCount : bundles.length}
          </span>
        </div>
      </div>

      {status === "not_exercised" ? (
        <p className="evidence-not-exercised-note">{t.notExercised}</p>
      ) : (
        <div className="evidence-bundles-stack">
          {bundles.map((bundle) => (
            <article
              key={`${bundle.bundle}-${bundle.snapshot_sha256}`}
              className={`evidence-bundle-item ${bundle.path_escape ? "has-path-escape" : ""}`}
            >
              {bundle.path_escape && (
                <div className="evidence-path-escape-alert" role="alert">
                  <AlertTriangle size={16} />
                  <div>
                    <b>{t.pathEscapeTitle}</b>
                    <small>{t.pathEscapeBody}</small>
                  </div>
                </div>
              )}

              <div className="evidence-bundle-title">
                <code>{bundle.bundle}</code>
                <div className="evidence-dual-badges">
                  <span className={`ev-badge integrity-${bundle.status}`}>
                    {bundle.status === "passed" ? (
                      <CheckCircle2 size={12} />
                    ) : (
                      <ShieldAlert size={12} />
                    )}
                    {t.integrityLabel}: {bundle.status.toUpperCase()}
                  </span>
                  <span
                    className={`ev-badge completeness-${bundle.data_status ?? "null"}`}
                  >
                    {t.completenessLabel}:{" "}
                    {bundle.data_status ? bundle.data_status.toUpperCase() : "NULL"}
                  </span>
                </div>
              </div>

              <dl className="evidence-bundle-dl">
                <div>
                  <dt>{t.intervalLabel}</dt>
                  <dd>
                    {bundle.market} · {bundle.interval}
                  </dd>
                </div>
                <div>
                  <dt>{t.symbolsLabel}</dt>
                  <dd>
                    {bundle.symbols_checked.length > 0
                      ? bundle.symbols_checked.join(", ")
                      : "—"}
                  </dd>
                </div>
                <div>
                  <dt>{t.sourceLabel}</dt>
                  <dd>{bundle.source ?? t.nullVal}</dd>
                </div>
                <div>
                  <dt>{t.sizeLabel}</dt>
                  <dd>
                    {bundle.snapshot_size_bytes !== null
                      ? `${bundle.snapshot_size_bytes.toLocaleString("en-US")} bytes`
                      : t.nullVal}
                  </dd>
                </div>
                <div>
                  <dt>{t.schemasLabel}</dt>
                  <dd>
                    <code>{bundle.manifest_schema_version ?? "null"}</code> /{" "}
                    <code>{bundle.snapshot_schema_version ?? "null"}</code>
                  </dd>
                </div>
                <div>
                  <dt>{t.timestampsLabel}</dt>
                  <dd>
                    {bundle.generated_at_utc ?? "null"} ·{" "}
                    {bundle.persisted_at_utc ?? "null"} ·{" "}
                    {bundle.binance_server_time_utc ?? "null"}
                  </dd>
                </div>
                <div className="ev-wide">
                  <dt>{t.hashesLabel}</dt>
                  <dd>
                    <code>snap: {bundle.snapshot_sha256}</code>
                    <br />
                    <code>man: {bundle.manifest_sha256}</code>
                  </dd>
                </div>
                <div className="ev-wide">
                  <dt>{t.windowLabel}</dt>
                  <dd>
                    <code>{JSON.stringify(bundle.window)}</code>
                  </dd>
                </div>
              </dl>

              <div className="evidence-findings-block">
                <b>{t.findingsLabel}:</b>
                {bundle.findings.length === 0 ? (
                  <small>{t.noFindings}</small>
                ) : (
                  <ul>
                    {bundle.findings.map((finding, idx) => (
                      <li key={idx}>{finding}</li>
                    ))}
                  </ul>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
