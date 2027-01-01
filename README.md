# BioReverse AI

BioReverse AI is a research-support prototype for literature and public biological data. It does not diagnose, prescribe, or establish clinical efficacy. See [project documentation](docs/README.md) for requirements, architecture, roadmap, risks, and acceptance gates.

## Current development status

The local prototype supports a workflow from workspace creation to Europe PMC literature search and source persistence, JSON sample-table import and validation, reproducible two-group Welch analysis with Benjamini-Hochberg correction, computational-association hypothesis drafting, human review decisions, and versioned JSON reports. Authentication, file uploads, claim-level citation entailment checks, independent scientific/security validation, and production controls are not implemented. Keep it on a trusted local machine and use synthetic or permitted public data only.

## Backend local setup

Requires Python 3.11 or later.

```powershell
cd backend
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

API docs are available at `http://127.0.0.1:8000/docs`; health at `/health`. Literature search needs network access to Europe PMC. Do not send personal health information.

## Full local development stack

With Docker Compose installed, run `docker compose up --build`. The UI is at `http://localhost:3000`, API docs at `http://localhost:8000/docs`, and PostgreSQL is local development storage. Compose credentials are for local development only and must not be reused in a hosted deployment. Authentication and organization isolation are not implemented; keep this prototype on a trusted local machine.

## Dataset import and analysis

The UI includes an editable JSON sample table. Each sample has a unique `sample_id`, a `group` (`reference` or `comparison`), and a `features` map. Import with `POST /api/v1/workspaces/{workspace_id}/datasets`, then run analysis with `POST /api/v1/workspaces/{workspace_id}/datasets/{dataset_id}/analysis/differential`. At least two samples per group, identical feature names, finite numeric values, and unique sample IDs are required. Each import is hashed and stored with its quality summary. Analysis records the dataset hash, method version, input groups, and output.

The analysis uses Welch's two-sample t-test and Benjamini-Hochberg correction. Statistical results are exploratory and do not establish biological causation or clinical relevance. The inline endpoint `POST /api/v1/analysis/differential` remains available for direct numeric requests.

After analysis, use `POST /api/v1/workspaces/{workspace_id}/hypotheses/from-analysis/{analysis_run_id}` to draft hypotheses, `POST /api/v1/hypotheses/{hypothesis_id}/review` to record a decision, and `POST /api/v1/workspaces/{workspace_id}/reports` to create a report version. Reports can be listed through `GET /api/v1/workspaces/{workspace_id}/reports`.

## Validation

Run backend checks from `backend/` with `py -m pytest` and `py -m ruff check app tests migrations`. Run frontend checks from `frontend/` with `npm run lint` and `npm run build`. Software checks do not establish scientific validity, clinical efficacy, privacy compliance, or production readiness. MVP acceptance gates remain open until the benchmark, security, and review evidence in the docs is recorded.
