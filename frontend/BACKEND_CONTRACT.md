# Front-End to Local Engine Contract Requirements

**Status:** Typed TypeScript contract aligned (`frontend/src/lib/maleContract.ts`); live transport not yet wired.  
**Scope:** Browser UI <-> Future Local API / IPC Bridge (`local_engine` + Codex Binance evidence bundles).

This document records the exact typed contract expected by the Phase 5 React frontend without inventing unverified HTTP endpoints or connecting the UI directly to Python or the local filesystem.

---

## 1. Required Adapter Surface (`MaleBackendAdapter`)

The frontend consumes a single typed adapter interface defined in `frontend/src/lib/maleContract.ts`:

| Method | Purpose | Expected Behavior |
|---|---|---|
| `getEngineStatus()` | Health & capability handshake | Returns `connected`, `readOnly: true`, `approvalGateEnforced: true`, `engineLabel`, `version`, and `supportedJobTypes`. Never implies live status when offline. |
| `listJobs()` | Job Queue & Execution History | Returns `AsyncResource<MaJobEnvelope[]>` covering `inbox`, `awaiting_approval`, `validated`, `running`, `completed`, `failed`, and `cancelled` states. |
| `submitJobDraft(draft)` | Submit `ma.job/v1` request | Accepts `MaJobDraftInput` (`market.opening_report`, `market.closing_report`, `market.intraday_snapshot`, or `skills.audit`). Backend must enforce `approval.required = true` and `approval.granted = false`. |
| `decideApproval(input)` | Explicit human approval or rejection | Accepts `{ jobId, decision: "approve" \| "reject", reviewer, rationale, confirmedReadOnly }`. Approval transitions job to `validated` (never auto-executes). Rejection transitions job to `cancelled`. |
| `runApprovedJob(jobId)` | Execute a validated job | Rejects any job where `approval.granted !== true` or `lifecycleState !== "validated"`. |
| `listApprovalAudit()` | Traceability audit log | Returns chronological `ApprovalAuditRecord[]` with `eventId`, `jobId`, `action`, `reviewer`, `rationale`, and UTC `recordedAtUtc`. |
| `listReports()` | Confirmed report & evidence index | Returns `ReportArtifactRecord[]`. Only artifacts with `fileConfirmedByBackend: true` may be rendered as downloadable/openable PDFs. Report-linked manifests are separate from the workspace Binance snapshot audit. |
| `getWorkspaceEvidenceAudit()` | Top-level Binance evidence audit | Returns `AsyncResource<BinanceEvidenceAuditResult>` matching `{ status, bundles }`. |

---

## 2. Exact Binance Evidence Audit Contract (Aligned with Backend)

The Local Engine adds `binance_evidence_status` and `binance_evidence_bundles` to the `skills.audit` execution result. These fields summarize a workspace-wide scan, not evidence attached to every job or individual report. A future adapter may expose the same summary through `getWorkspaceEvidenceAudit()`; its transport remains pending.

```ts
export type BinanceEvidenceStatus = "passed" | "failed" | "not_exercised";

export interface BinanceEvidenceAuditResult {
  status: BinanceEvidenceStatus;
  bundles: BinanceEvidenceBundleAudit[];
}

export interface BinanceEvidenceBundleAudit {
  bundle: string;
  status: "passed" | "failed";
  market: string;
  interval: string;
  manifest_schema_version: string | null;
  snapshot_schema_version: string | null;
  data_status: "complete" | "partial" | "unavailable" | null;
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
```

### Mandatory Semantic Distinctions Enforced in the UI

1. **Integrity vs. Completeness (`status` vs. `data_status`):**
   - Bundle `status` (`"passed" | "failed"`) reports whether the bundle's integrity and metadata checks passed.
   - `data_status` (`"complete" | "partial" | "unavailable" | null`) reports market-data completeness. A valid bundle (`status: "passed"`) may contain `"partial"` or `"unavailable"` data, and a `"failed"` bundle may still declare `"complete"` data. Both badges are displayed independently.
2. **`not_exercised` Handling:**
   - `"not_exercised"` means no evidence bundle was found. The UI must never display `"not_exercised"` as `"passed"` or show a `0` bundle count; it renders `"Not exercised (No evidence bundle found)"` and `"—"` count.
3. **Security Alert (`path_escape: true`):**
   - `path_escape: true` is treated and rendered as a critical security finding alerting the reviewer that the bundle reference escapes the allowed workspace boundary.
4. **Demo Provenance Separation (`isDemo`):**
   - `isDemo` is strictly frontend/demo-mode metadata (carried on wrapper models like `MaJobEnvelope`, `ReportArtifactRecord`, and `AsyncResource`) and is **not** a field on backend `BinanceEvidenceBundleAudit` or `BinanceEvidenceAuditResult` payloads.

---

## 3. Remaining Prerequisites Before Live Backend Connection

1. **Transport Binding & Origin Policy:** Agree on the exact local HTTP or IPC transport base URL, port, and CORS rules so Vite dev (`5173`) and packaged desktop builds communicate safely without exposing filesystem paths.
2. **Evidence Summary Delivery:** Expose the workspace-wide summary through the `skills.audit` result or a dedicated workspace-audit read operation. Do not attach it to each report unless a separate backend relationship is defined.
3. **Report Artifact Retrieval Contract:** Define a safe read-only artifact fetch route keyed by `reportId` or backend-validated relative path (blocking `..` traversal) plus JSON manifest inspection.
4. **Structured Error Envelope:** Standardize `{ code, message, retryable }` errors for Binance HTTP 451 / rate limits (`418`/`429`), validation rejections, and unapproved execution attempts.
5. **Skill Audit Execution & History:** Confirm `skills.audit` parameter schema (`auditScope`, `auditProfile`) and per-check findings structure.
