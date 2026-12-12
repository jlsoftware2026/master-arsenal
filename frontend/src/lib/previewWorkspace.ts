import {
  JOB_OUTPUT_DESTINATIONS,
  SKILL_TO_JOB_TYPE,
  type ApprovalAuditRecord,
  type ApprovalDecisionInput,
  type BinanceEvidenceAuditResult,
  type BinanceEvidenceBundleAudit,
  type EngineStatusContract,
  type MaJobDraftInput,
  type MaJobEnvelope,
  type PreviewSimulationMode,
  type ReportArtifactRecord,
  type SkillId,
} from "./maleContract";

export interface LocalJobDraft {
  draftId: string;
  savedAtUtc: string;
  envelope: MaJobEnvelope;
}

export interface ValidationIssue {
  field: "assets" | "window" | "general";
  messageEn: string;
  messageEs: string;
}

const SYMBOL_RE = /^[A-Z0-9]{4,18}$/;

export function parseSymbolList(raw: string): string[] {
  return raw
    .split(",")
    .map((item) => item.trim().toUpperCase())
    .filter(Boolean);
}

export function validateJobDraftInput(
  skillId: SkillId,
  rawAssets: string,
): ValidationIssue[] {
  const issues: ValidationIssue[] = [];
  if (skillId === "audit") {
    return issues;
  }

  const symbols = parseSymbolList(rawAssets);
  if (symbols.length === 0) {
    issues.push({
      field: "assets",
      messageEn: "Enter at least one market symbol (e.g. BTCUSDT, ETHUSDT).",
      messageEs: "Ingresa al menos un símbolo de mercado (ej. BTCUSDT, ETHUSDT).",
    });
    return issues;
  }

  const invalid = symbols.filter((sym) => !SYMBOL_RE.test(sym));
  if (invalid.length > 0) {
    issues.push({
      field: "assets",
      messageEn: `Invalid symbol format: ${invalid.join(", ")}. Use uppercase alphanumeric tickers such as BTCUSDT.`,
      messageEs: `Formato de símbolo inválido: ${invalid.join(", ")}. Usa tickers alfanuméricos como BTCUSDT.`,
    });
  }

  if (!symbols.includes("BTCUSDT") || !symbols.includes("ETHUSDT")) {
    issues.push({
      field: "assets",
      messageEn:
        "Core MASTER ARSENAL policy requires BTCUSDT and ETHUSDT for market reports; the backend may reject requests omitting them.",
      messageEs:
        "La política principal de MASTER ARSENAL requiere BTCUSDT y ETHUSDT; el backend puede rechazar solicitudes que los omitan.",
    });
  }

  return issues;
}

export function buildMaJobEnvelope(
  draft: MaJobDraftInput,
  options?: { isDemo?: boolean; lifecycleState?: MaJobEnvelope["lifecycleState"] },
): MaJobEnvelope {
  const now = new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
  const uuid =
    typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
      ? crypto.randomUUID()
      : `00000000-0000-4000-8000-${Date.now().toString(16).padStart(12, "0").slice(-12)}`;

  return {
    schema: "ma.job/v1",
    jobId: uuid,
    createdAtUtc: now,
    updatedAtUtc: now,
    requestedBy: draft.requestedBy,
    skillId: draft.skillId,
    jobType: draft.jobType,
    parameters: draft.parameters,
    output: {
      format: draft.outputFormat,
      directory: JOB_OUTPUT_DESTINATIONS[draft.jobType],
    },
    // Approval can NEVER be pre-granted by the browser UI.
    approval: {
      required: true,
      granted: false,
    },
    lifecycleState: options?.lifecycleState ?? "draft_local",
    isDemo: options?.isDemo ?? true,
  };
}

export function getEngineStatusForMode(
  mode: PreviewSimulationMode,
): EngineStatusContract {
  return {
    connected: false,
    readOnly: true,
    approvalGateEnforced: true,
    engineLabel:
      mode === "demo"
        ? "Demo Workflow Simulation"
        : "MASTER ARSENAL Local Engine",
    version: null,
    activeMode: mode,
    supportedJobTypes: Object.values(SKILL_TO_JOB_TYPE),
    contractStatus:
      mode === "demo" ? "simulated_demo" : "pending_backend_integration",
  };
}

// Pure backend-shaped sample bundles (intentionally free of any `isDemo` field).
const DEMO_INTRADAY_BUNDLE: BinanceEvidenceBundleAudit = {
  bundle: "data/evidence/spot/2026-12-12/intraday-spot-1h.bundle.json",
  status: "passed",
  market: "spot",
  interval: "1h",
  manifest_schema_version: "1.0.0",
  snapshot_schema_version: "1.0.0",
  data_status: "complete",
  source: "binance_public_rest",
  symbols_checked: ["BTCUSDT", "ETHUSDT"],
  generated_at_utc: "2026-12-12T12:14:30Z",
  persisted_at_utc: "2026-12-12T12:14:45Z",
  binance_server_time_utc: "2026-12-12T12:14:29Z",
  window: {
    start_utc: "2026-12-12T00:00:00Z",
    end_utc: "2026-12-12T12:00:00Z",
    warmup_candles: 250,
  },
  snapshot_sha256: "9a3f88e104d2c1a9b044f7c12d8e5f91003a2b4c5d6e7f8a9b0c1d2e3f4a5b6c",
  manifest_sha256: "3e7b11c409f1a2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7",
  snapshot_size_bytes: 184320,
  findings: [],
  path_escape: false,
};

const DEMO_OPENING_PARTIAL_BUNDLE: BinanceEvidenceBundleAudit = {
  bundle: "data/evidence/spot/2026-12-12/opening-spot-1h.bundle.json",
  status: "passed",
  market: "spot",
  interval: "1h",
  manifest_schema_version: "1.0.0",
  snapshot_schema_version: "1.0.0",
  data_status: "partial",
  source: "binance_public_rest",
  symbols_checked: ["BTCUSDT", "ETHUSDT"],
  generated_at_utc: "2026-12-12T09:13:50Z",
  persisted_at_utc: "2026-12-12T09:14:02Z",
  binance_server_time_utc: "2026-12-12T09:13:49Z",
  window: {
    start_utc: "2026-12-11T04:00:00Z",
    end_utc: "2026-12-12T04:00:00Z",
    timezone: "America/Santo_Domingo",
  },
  snapshot_sha256: "4c81e09ba33f10e2b918273645a0f1e2d3c4b5a69788796a5b4c3d2e1f0a9b8c",
  manifest_sha256: "7f2a01b9c8d7e6f5a4b3c2d1e0f9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1",
  snapshot_size_bytes: 172040,
  findings: [
    "Integrity & manifest checks passed, while optional USD-M derivatives context was unavailable (data_status = partial).",
  ],
  path_escape: false,
};

const DEMO_FAILED_INTEGRITY_COMPLETE_DATA_BUNDLE: BinanceEvidenceBundleAudit = {
  bundle: "data/evidence/usdm/2026-12-11/closing-usdm-4h.bundle.json",
  status: "failed",
  market: "usdm",
  interval: "4h",
  manifest_schema_version: "1.0.0",
  snapshot_schema_version: "1.0.0",
  data_status: "complete",
  source: "binance_public_rest",
  symbols_checked: ["BTCUSDT", "ETHUSDT"],
  generated_at_utc: "2026-12-11T20:04:10Z",
  persisted_at_utc: "2026-12-11T20:04:15Z",
  binance_server_time_utc: "2026-12-11T20:04:09Z",
  window: {
    start_utc: "2026-12-10T04:00:00Z",
    end_utc: "2026-12-11T04:00:00Z",
  },
  snapshot_sha256: "11223344556677889900aabbccddeeff00112233445566778899aabbccddeeff",
  manifest_sha256: "mismatch-observed-000000000000000000000000000000000000000000000000",
  snapshot_size_bytes: 165900,
  findings: [
    "manifest_sha256 verification failed even though snapshot declared data_status = complete.",
  ],
  path_escape: false,
};

const DEMO_PATH_ESCAPE_BUNDLE: BinanceEvidenceBundleAudit = {
  bundle: "../../outside-workspace/rogue.bundle.json",
  status: "failed",
  market: "spot",
  interval: "15m",
  manifest_schema_version: null,
  snapshot_schema_version: null,
  data_status: "unavailable",
  source: null,
  symbols_checked: [],
  generated_at_utc: null,
  persisted_at_utc: null,
  binance_server_time_utc: null,
  window: {},
  snapshot_sha256: "unavailable",
  manifest_sha256: "unavailable",
  snapshot_size_bytes: null,
  findings: [
    "CRITICAL SECURITY FINDING: path_escape=true detected; bundle reference resolves outside workspace evidence root.",
  ],
  path_escape: true,
};

export function createInitialDemoEvidenceAudit(): BinanceEvidenceAuditResult {
  return {
    status: "failed",
    bundles: [
      DEMO_INTRADAY_BUNDLE,
      DEMO_OPENING_PARTIAL_BUNDLE,
      DEMO_FAILED_INTEGRITY_COMPLETE_DATA_BUNDLE,
      DEMO_PATH_ESCAPE_BUNDLE,
    ],
  };
}

export function createInitialDemoJobs(): MaJobEnvelope[] {
  return [
    {
      schema: "ma.job/v1",
      jobId: "7a4d2c10-91e4-4b2b-9f11-111111111001",
      createdAtUtc: "2026-12-12T12:15:00Z",
      updatedAtUtc: "2026-12-12T12:16:00Z",
      requestedBy: "user",
      skillId: "intraday",
      jobType: "market.intraday_snapshot",
      parameters: {
        market: "spot",
        symbols: ["BTCUSDT", "ETHUSDT"],
        interval: "1h",
        window: "session",
        notes: "Sample intraday snapshot awaiting human review before execution.",
      },
      output: { format: "pdf+json", directory: "reports/intraday" },
      approval: { required: true, granted: false },
      lifecycleState: "awaiting_approval",
      binance_evidence_status: "passed",
      binance_evidence_bundles: [DEMO_INTRADAY_BUNDLE],
      isDemo: true,
    },
    {
      schema: "ma.job/v1",
      jobId: "7a4d2c10-91e4-4b2b-9f11-111111111002",
      createdAtUtc: "2026-12-12T11:40:00Z",
      updatedAtUtc: "2026-12-12T11:42:00Z",
      requestedBy: "user",
      skillId: "audit",
      jobType: "skills.audit",
      parameters: {
        auditScope: "all",
        auditProfile: "full",
        notes: "Verify all 4 skill contracts (no evidence bundle found -> not_exercised).",
      },
      output: { format: "pdf+json", directory: "reports/audit" },
      approval: { required: true, granted: false },
      lifecycleState: "awaiting_approval",
      binance_evidence_status: "not_exercised",
      binance_evidence_bundles: [],
      isDemo: true,
    },
    {
      schema: "ma.job/v1",
      jobId: "7a4d2c10-91e4-4b2b-9f11-111111111003",
      createdAtUtc: "2026-12-12T09:10:00Z",
      updatedAtUtc: "2026-12-12T09:15:00Z",
      requestedBy: "user",
      skillId: "opening",
      jobType: "market.opening_report",
      parameters: {
        market: "spot",
        symbols: ["BTCUSDT", "ETHUSDT"],
        interval: "1h",
        window: "previous",
      },
      output: { format: "pdf+json", directory: "reports/opening" },
      approval: {
        required: true,
        granted: true,
        reviewer: "Demo Reviewer",
        rationale: "Routine previous-session review; partial data disclosed.",
        decidedAtUtc: "2026-12-12T09:12:00Z",
      },
      lifecycleState: "completed",
      outcomeSummary: "Sample report metadata generated (Demo simulation only).",
      reportId: "demo-rep-opening-01",
      binance_evidence_status: "passed",
      binance_evidence_bundles: [DEMO_OPENING_PARTIAL_BUNDLE],
      isDemo: true,
    },
    {
      schema: "ma.job/v1",
      jobId: "7a4d2c10-91e4-4b2b-9f11-111111111004",
      createdAtUtc: "2026-12-11T20:05:00Z",
      updatedAtUtc: "2026-12-11T20:08:00Z",
      requestedBy: "user",
      skillId: "closing",
      jobType: "market.closing_report",
      parameters: {
        market: "usdm",
        symbols: ["BTCUSDT", "ETHUSDT"],
        interval: "4h",
        window: "previous",
      },
      output: { format: "pdf", directory: "reports/closing" },
      approval: {
        required: true,
        granted: false,
        reviewer: "Demo Reviewer",
        rationale: "Rejected: bundle manifest_sha256 failed audit even though data_status was complete.",
        decidedAtUtc: "2026-12-11T20:08:00Z",
      },
      lifecycleState: "cancelled",
      cancellationReason:
        "Rejected: bundle manifest_sha256 failed audit even though data_status was complete.",
      binance_evidence_status: "failed",
      binance_evidence_bundles: [DEMO_FAILED_INTEGRITY_COMPLETE_DATA_BUNDLE],
      isDemo: true,
    },
  ];
}

export function createInitialDemoAudit(): ApprovalAuditRecord[] {
  return [
    {
      eventId: "demo-evt-01",
      jobId: "7a4d2c10-91e4-4b2b-9f11-111111111003",
      skillId: "opening",
      jobType: "market.opening_report",
      action: "approved",
      reviewer: "Demo Reviewer",
      rationale: "Routine previous-session review; partial data disclosed.",
      recordedAtUtc: "2026-12-12T09:12:00Z",
      isDemo: true,
    },
    {
      eventId: "demo-evt-02",
      jobId: "7a4d2c10-91e4-4b2b-9f11-111111111004",
      skillId: "closing",
      jobType: "market.closing_report",
      action: "rejected",
      reviewer: "Demo Reviewer",
      rationale:
        "Rejected: bundle manifest_sha256 failed audit even though data_status was complete.",
      recordedAtUtc: "2026-12-11T20:08:00Z",
      isDemo: true,
    },
  ];
}

export function createInitialDemoReports(): ReportArtifactRecord[] {
  return [
    {
      reportId: "demo-rep-opening-01",
      jobId: "7a4d2c10-91e4-4b2b-9f11-111111111003",
      skillId: "opening",
      title: "Opening Market Analysis — Passed Integrity, Partial Completeness (Demo)",
      generatedAtUtc: "2026-12-12T09:15:00Z",
      format: "pdf",
      fileConfirmedByBackend: false,
      relativePath: "reports/opening/demo-opening-sample.pdf",
      sha256: "4c81e09ba33f10e2b918273645a0f1e2d3c4b5a69788796a5b4c3d2e1f0a9b8c",
      binance_evidence_status: "passed",
      binance_evidence_bundles: [DEMO_OPENING_PARTIAL_BUNDLE],
      isDemo: true,
    },
    {
      reportId: "demo-rep-audit-security-02",
      jobId: "7a4d2c10-91e4-4b2b-9f11-111111111004",
      skillId: "audit",
      title: "Evidence Audit Sample — Path Escape & Failed Manifest Check (Demo)",
      generatedAtUtc: "2026-12-11T20:08:00Z",
      format: "pdf",
      fileConfirmedByBackend: false,
      relativePath: "reports/audit/demo-evidence-audit-sample.pdf",
      sha256: "11223344556677889900aabbccddeeff00112233445566778899aabbccddeeff",
      binance_evidence_status: "failed",
      binance_evidence_bundles: [
        DEMO_FAILED_INTEGRITY_COMPLETE_DATA_BUNDLE,
        DEMO_PATH_ESCAPE_BUNDLE,
      ],
      isDemo: true,
    },
  ];
}

export function applyDemoApprovalDecision(
  jobs: MaJobEnvelope[],
  audit: ApprovalAuditRecord[],
  input: ApprovalDecisionInput,
): { jobs: MaJobEnvelope[]; audit: ApprovalAuditRecord[]; updated: MaJobEnvelope } {
  if (!input.confirmedReadOnly) {
    throw new Error("Read-only boundary confirmation is required.");
  }
  if (!input.reviewer.trim() || !input.rationale.trim()) {
    throw new Error("Reviewer identity and rationale are required.");
  }
  const now = new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
  let target: MaJobEnvelope | null = null;
  const nextJobs = jobs.map((job) => {
    if (job.jobId !== input.jobId || job.lifecycleState !== "awaiting_approval") {
      return job;
    }
    const approved = input.decision === "approve";
    target = {
      ...job,
      updatedAtUtc: now,
      lifecycleState: approved ? "validated" : "cancelled",
      cancellationReason: approved ? undefined : input.rationale.trim(),
      approval: {
        required: true,
        granted: approved,
        reviewer: input.reviewer.trim(),
        rationale: input.rationale.trim(),
        decidedAtUtc: now,
      },
    };
    return target;
  });

  if (!target) {
    throw new Error("Job is not awaiting approval.");
  }

  const resolvedTarget: MaJobEnvelope = target;
  const nextAudit: ApprovalAuditRecord[] = [
    {
      eventId: `demo-evt-${Date.now().toString(36)}`,
      jobId: resolvedTarget.jobId,
      skillId: resolvedTarget.skillId,
      jobType: resolvedTarget.jobType,
      action: input.decision === "approve" ? "approved" : "rejected",
      reviewer: input.reviewer.trim(),
      rationale: input.rationale.trim(),
      recordedAtUtc: now,
      isDemo: true,
    },
    ...audit,
  ];

  return { jobs: nextJobs, audit: nextAudit, updated: resolvedTarget };
}
