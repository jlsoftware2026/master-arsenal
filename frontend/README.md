# MASTER ARSENAL Front-End

React + TypeScript + JavaScript + Vite workspace for the Trading Intelligence desktop experience.

## Requirements

- Node.js 20.19+ or 22.12+
- npm

## Run in GitHub Codespaces or Locally

From the repository root:

```bash
cd frontend
npm install
npm run dev
```

Open forwarded port **5173**. The Vite server binds to `0.0.0.0` so the forwarded port is reachable from the browser.

## Available scripts

- `npm run dev` — start the development server.
- `npm run typecheck` — check TypeScript.
- `npm run build` — type-check and create a production build in `dist/`.
- `npm run preview` — preview the production build on port 4173.

## JavaScript and TypeScript

Both are supported. TypeScript is enabled for TS/TSX files; `allowJs` is enabled so JavaScript modules can be imported directly. Keep plain JavaScript where it is the clearer choice and use TypeScript where explicit contracts and component props add value.

## Phase 5 Workflows & Preview States

All Operations (`Job Center`, `Approvals`, `Execution History`), `Report Library`, and `Settings` screens are implemented against typed contracts in `src/lib/maleContract.ts` and documented in `frontend/BACKEND_CONTRACT.md`.

- **Default State (`Disconnected`):** No backend HTTP endpoints, Python imports, or local filesystem reads are wired. Missing backend counts display `—` (never `0`).
- **UI State Simulation Bar:** Every Operations, Reports, Dashboard, and Settings screen includes a state-switcher allowing reviewers to test `Disconnected`, `Loading`, `Error`, `No data (0 confirmed)`, and `Demo simulation` (`DEMO` fixtures in browser memory only).
- **Governance & Safety Preserved:** Job Center builds `ma.job/v1` drafts with `approval.required = true` and `approval.granted = false`. Approvals requires reviewer identity, written rationale, and read-only boundary confirmation before any simulated approval or rejection. Execution remains separated from approval.
