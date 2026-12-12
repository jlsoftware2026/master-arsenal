/**
 * Typed frontend-to-backend integration contract for MASTER ARSENAL Local Engine (MALE).
 *
 * IMPORTANT:
 * - No backend endpoints or filesystem/Python bridges are implemented or invented here.
 * - Any live adapter must be wired through an explicitly documented local bridge contract
 *   once the transport for `binance_evidence_status` and `binance_evidence_bundles` is finalized.
 * - `isDemo` is strictly frontend/demo-mode metadata and is NEVER part of backend audit payloads.
 */

export type Locale = "en" | "es";

export type SkillId = "opening" | "closing" | "intraday" | "audit";

export type JobTypeId =
  | "market.opening_report"
  | "market.closing_report"
  | "market.intraday_snapshot"
  | "skills.audit";

export type MarketScope = "spot" | "usdm";

export type JobLifecycleState =
  | "draft_local"
  | "inbox"
  | "awaiting_approval"
  | "validated"
  | "running"
  | "completed"
  | "failed"
  | "cancelled";

export type PreviewSimulationMode =
  | "disconnected"
  | "loading"
  | "error"
  | "empty"
  | "demo";

export type AsyncResourceStatus =
  | "disconnected"
  | "loading"
  | "error"
  | "empty"
  | "ready";

export interface BackendErrorDetail {
  code: string;
  message: string;
  retryable: boolean;
}

export interface AsyncResource<T> {
  status: AsyncResourceStatus;
  data: T | null;
  error?: BackendErrorDetail;
  isDemo: boolean;
  lastUpdatedUtc?: string;
}

export interface EngineStatusContract {
  connected: boolean;
  readOnly: true;
  approvalGateEnforced: true;
  engineLabel: string;
  version: string | null;
  activeMode: PreviewSimulationMode;
  supportedJobTypes: JobTypeId[];
  contractStatus: "pending_backend_integration" | "simulated_demo";
}

export interface MaJobOutputContract {
  format: "pdf" | "json" | "pdf+json";
  directory: string;
}

export interface MaJobApprovalContract {
  required: true;
  granted: boolean;
  reviewer?: string;
  rationale?: string;
  decidedAtUtc?: string;
}

/**
 * Exact backend audit payload types (no frontend `isDemo` field allowed here).
 * - `status` reflects bundle integrity & metadata validation.
 * - `data_status` reflects market-data completeness (orthogonal to `status`).
 * - `not_exercised` indicates no evidence bundle was found (distinct from `passed` and `0`).
 * - `path_escape: true` is a critical security finding.
 */
export type BinanceEvidenceStatus = "passed" | "failed" | "not_exercised";

export type BinanceEvidenceBundleStatus = "passed" | "failed";

export type BinanceMarketDataStatus = "complete" | "partial" | "unavailable";

export interface BinanceEvidenceBundleAudit {
  bundle: string;
  status: BinanceEvidenceBundleStatus;
  market: string;
  interval: string;
  manifest_schema_version: string | null;
  snapshot_schema_version: string | null;
  data_status: BinanceMarketDataStatus | null;
  source: string | null;
  symbols_checked: string[];
  generated_at_utc: string | null;
  persisted_at_utc: string | null;
  binance_server_time_utc: string | null;
  window: Record<string, unknown>;
  snapshot_sha256: string;
  manifest_sha256: string;
  snapshot_size_bytes: number | null;
  findings: string[];
  path_escape: boolean;
}

export interface BinanceEvidenceAuditResult {
  status: BinanceEvidenceStatus;
  bundles: BinanceEvidenceBundleAudit[];
}

export interface LocalEngineEvidenceSummary {
  binance_evidence_status: BinanceEvidenceStatus;
  binance_evidence_bundles: BinanceEvidenceBundleAudit[];
}

export interface MaJobParameters {
  market?: MarketScope;
  symbols?: string[];
  interval?: string;
  window?: string;
  auditScope?: "all" | SkillId;
  auditProfile?: "full" | "package" | "governance";
  notes?: string;
}

export interface MaJobDraftInput {
  skillId: SkillId;
  jobType: JobTypeId;
  requestedBy: "user";
  parameters: MaJobParameters;
  outputFormat: "pdf" | "json" | "pdf+json";
}

export interface MaJobEnvelope {
  schema: "ma.job/v1";
  jobId: string;
  createdAtUtc: string;
  updatedAtUtc: string;
  requestedBy: "user" | "chatgpt" | "claude";
  skillId: SkillId;
  jobType: JobTypeId;
  parameters: MaJobParameters;
  output: MaJobOutputContract;
  approval: MaJobApprovalContract;
  lifecycleState: JobLifecycleState;
  cancellationReason?: string;
  outcomeSummary?: string;
  binance_evidence_status?: BinanceEvidenceStatus;
  binance_evidence_bundles?: BinanceEvidenceBundleAudit[];
  reportId?: string;
  isDemo: boolean;
}

export interface ApprovalDecisionInput {
  jobId: string;
  decision: "approve" | "reject";
  reviewer: string;
  rationale: string;
  confirmedReadOnly: boolean;
}

export interface ApprovalAuditRecord {
  eventId: string;
  jobId: string;
  skillId: SkillId;
  jobType: JobTypeId;
  action: "approved" | "rejected";
  reviewer: string;
  rationale: string;
  recordedAtUtc: string;
  isDemo: boolean;
}

export interface ReportArtifactRecord {
  reportId: string;
  jobId: string;
  skillId: SkillId;
  title: string;
  generatedAtUtc: string;
  format: "pdf";
  fileConfirmedByBackend: boolean;
  relativePath?: string;
  sha256?: string;
  binance_evidence_status?: BinanceEvidenceStatus;
  binance_evidence_bundles?: BinanceEvidenceBundleAudit[];
  isDemo: boolean;
}

/**
 * Interface that any future local bridge transport must satisfy.
 * Keeps React UI completely decoupled from Python internals and local filesystems.
 */
export interface MaleBackendAdapter {
  readonly mode: PreviewSimulationMode;
  getEngineStatus(): Promise<EngineStatusContract>;
  listJobs(): Promise<AsyncResource<MaJobEnvelope[]>>;
  submitJobDraft(draft: MaJobDraftInput): Promise<MaJobEnvelope>;
  decideApproval(input: ApprovalDecisionInput): Promise<MaJobEnvelope>;
  runApprovedJob(jobId: string): Promise<MaJobEnvelope>;
  listApprovalAudit(): Promise<AsyncResource<ApprovalAuditRecord[]>>;
  listReports(): Promise<AsyncResource<ReportArtifactRecord[]>>;
  getEvidenceAudit(): Promise<AsyncResource<BinanceEvidenceAuditResult>>;
}

export const SKILL_TO_JOB_TYPE: Record<SkillId, JobTypeId> = {
  opening: "market.opening_report",
  closing: "market.closing_report",
  intraday: "market.intraday_snapshot",
  audit: "skills.audit",
};

export const JOB_OUTPUT_DESTINATIONS: Record<JobTypeId, string> = {
  "market.opening_report": "reports/opening",
  "market.closing_report": "reports/closing",
  "market.intraday_snapshot": "reports/intraday",
  "skills.audit": "reports/audit",
};
