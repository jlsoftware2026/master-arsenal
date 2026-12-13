# Front-End Architecture — Trading Intelligence

## Purpose

Establish the first user-facing workspace for the capabilities currently present in MASTER ARSENAL: Binance opening analysis, closing analysis, intraday market analysis, and skills audit.

The first interface is intentionally limited to Trading Intelligence. It is not a promise of future modules that have not been implemented.

## Technology

- React for the component model and interactive UI.
- TypeScript for typed components, data contracts, and application flows.
- JavaScript remains a first-class option for small utilities and modules where static typing is not useful.
- Vite for the development server and production asset build.
- Hand-authored CSS for the initial design system.

The TypeScript configuration enables `allowJs`; JavaScript and TypeScript can coexist in the same source tree.

## Repository boundary

The application lives in `frontend/`. It is developed independently from the Python packages:

- `binance_data_engine/`
- `local_engine/`
- `report_engine/`

The browser UI must not access the local filesystem, MALE workspace files, or Python modules directly. Runtime communication will be introduced through the typed contract in `frontend/src/lib/maleContract.ts` (documented in `frontend/BACKEND_CONTRACT.md`) once the backend bridge is finalized.

## Navigation scope (Phase 5)

- **Dashboard:** Workspace overview, market watchlist status, skills summary, and recent activity.
- **Market Intelligence:** Opening Analysis, Closing Analysis, and Intraday Analysis workspaces (awaiting live feed).
- **Skills Management:** Skills Overview (catalog & configuration drafts) and Skills Audit, including the workspace-wide Binance snapshot audit.
- **Operations:** Job Center (`ma.job/v1` draft builder, validation, local draft queue, contract JSON inspector), Approvals (human-in-the-loop review, mandatory reviewer/rationale/read-only confirmation, audit trail), and Execution History (lifecycle separation between `validated` and `completed`).
- **Reports:** Report Library with the `fileConfirmedByBackend` gate and report-specific evidence only. Workspace Binance snapshot bundles remain in Skills Audit and do not replace per-report evidence manifests.
- **Settings:** General workspace settings and display preferences (bilingual `EN` / `ES`, table density, preview state switcher).

All workflows default to `Disconnected` until a live backend adapter is connected; interactive review fixtures are strictly opt-in and labeled `DEMO`.

## Data integrity and UX rules

- Demo values must be visibly identified as demo/preview data.
- Missing provider data must not be represented as zero or as a healthy/live state.
- Market data must expose source and freshness when real integration is added.
- Job actions must preserve MALE's validate/approve/run lifecycle and approval requirements.
- The UI must not bypass approval gates or add order execution/trading functionality.
- Reports must only be shown as available when the backend confirms the artifact exists.

## Development

See [frontend/README.md](../frontend/README.md) and [frontend/BACKEND_CONTRACT.md](../frontend/BACKEND_CONTRACT.md) for local commands and backend contract requirements.
