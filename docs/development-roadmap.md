# Development roadmap

**Status:** Initial plan, version 0.1  
**Date:** 2027-01-01

## Current progress (2027-01-01)

### Implementation update

The initial end-to-end local workflow is now implemented: workspace create/list/read; persisted Europe PMC search records; JSON sample-table import with validation, quality summary, and SHA-256; dataset-linked differential runs; deterministic computational-association drafts; review decisions; and versioned structured reports with review history and reproducibility lineage. The frontend supports the same path. Migration `0002_datasets` adds dataset persistence. This closes the core implementation path for phases 1-5, but does not close their acceptance gates: automated checks and scientific benchmarks have not been recorded in this update. Authentication, tenancy, uploaded files, citation entailment review, and phase 6 hardening remain out of scope for this local prototype.

The bullets below are the progress snapshot captured before this implementation update; use the update above for current scope.

- Planning documents completed under `docs/`.
- Initial backend foundation added: health endpoint, official Europe PMC search adapter, and two-group Welch analysis with BH correction and a focused unit test file.
- Continued Phase 1 foundation: SQLAlchemy workspace/source models and Alembic initial migration; local PostgreSQL Compose service; Next.js research prototype UI wired to search and example analysis; CI workflow for backend and frontend checks.
- Phase 2 progress: create/list/get workspace API and workspace-linked Europe PMC search with normalized source record persistence and provider-ID deduplication. Live retrieval retry/backoff, provider rate limiting, retraction refresh, connector jobs, and citation review remain.
- Validation blockers: npm PowerShell shim was blocked by execution policy; `npm.cmd` ran, but dependency installation did not finish in the restricted network environment. Python remains unavailable. No automated checks have passed locally.
- Execution blocker: this environment has no runnable Python installation (`py --version` reports “No installed Python found”; `python.exe` could not be launched). Tests have not run. Configure Python 3.11+ before claiming the code is validated.
- This is not yet the complete MVP vertical slice: persistence, jobs, dataset file ingestion, claim/hypothesis evidence model, critic/safety workflow, human review, report renderer, frontend, auth, and deployment configuration remain.

## 1. Delivery strategy

Deliver a narrow, end-to-end research workflow before broadening domain coverage. Each phase produces reviewable software and evidence of validation. No phase may mark clinical efficacy or production readiness based only on passing code tests.

## 2. Phase plan

### Phase 0 — Baseline and design (this documentation)

- Define product and software requirements, architecture, safety boundaries, risks, acceptance criteria, and traceability.
- Exit: stakeholders can review scope, assumptions, and measurable gates; unresolved deployment choices are listed.

### Phase 1 — Engineering foundation

- Establish backend/frontend projects, configuration, health endpoints, typed API contracts, database migration setup, local Compose, structured logging, and CI checks.
- Add synthetic fixtures and safe development defaults; no secrets or personal data.
- Exit: clean checkout can start locally from documented steps; migrations and basic contract checks work.

### Phase 2 — Retrieval and provenance

- Implement the Europe PMC official REST connector, normalized source record, query/job status, rate limiting, retries, deduplication, and provenance UI/API. Its initial search adapter exists; retry policy, persistence, rate limiting, and UI remain.
- Add citation validation for existence and matching source identifiers.
- Exit: fixture and live/sandbox retrieval paths behave as documented; partial and failed results are visible; no invented metadata.

### Phase 3 — Dataset and analysis slice

- Support an explicitly documented public or synthetic tabular expression dataset format. Validate IDs, groups, missingness, duplicates, and sample counts.
- Implement one predeclared differential analysis with effect size, uncertainty, multiple-testing correction, method/version, and reproducibility manifest.
- Exit: benchmark fixtures match independently computed reference outputs within specified tolerances; invalid data are rejected with useful diagnostics.

### Phase 4 — Evidence and hypothesis workflow

- Add claim/evidence relationships, evidence component display, competing hypotheses, model-independent structured generation, citation constraint checks, scientific critic, and deterministic safety validation.
- AI is optional; non-AI draft path remains usable. Treat source content as untrusted.
- Exit: benchmark claims are cited only to supplied records; unsupported and unsafe outputs are blocked or explicitly flagged.

### Phase 5 — Human review and reports

- Add review queue, reviewer decision/rationale, versioned structured reports and exports, and complete audit linkage.
- Exit: every report section is populated or explicitly marked unavailable; report can be regenerated from recorded inputs and versions.

### Phase 6 — Pilot hardening

- Add OIDC, tenant isolation tests, operational metrics/alerts, backup/restore drills, security testing, privacy/retention controls, accessibility review, load targets, and independent scientific review.
- Exit: deployment-specific acceptance thresholds and accountable owners are met and documented. If not, label as pilot/research prototype.

## 3. MVP vertical slice

Research question → retrieve literature via official API → normalize and verify citations/provenance → import validated public/synthetic expression table → run reproducible analysis → produce a cited, competing hypothesis draft with evidence/uncertainty labels → deterministic safety/critic checks → human review → structured research report.

## 4. Implementation order and dependencies

1. Repository conventions and local run path.
2. Domain schemas and migrations.
3. Connector interface and one provider.
4. Job lifecycle and idempotency.
5. Dataset validation and scientific analysis.
6. Evidence and hypothesis model.
7. Safety/critic gate and human review.
8. Report renderer and UI refinement.
9. Operational hardening.

## 5. Validation per phase

Use unit, integration, API contract, data integrity, statistical correctness, citation verification, safety, reproducibility, and end-to-end tests as applicable. Maintain benchmark fixtures with known expected outcomes. Document external API tests that are skipped due to credentials, network, rate limits, or terms. Do not describe an unrun test as passing. Independent review is required for scientific validity and production security claims.

## 6. Engineering decision records

Record significant choices with context, options, decision, consequences, and revisit trigger. First expected records: initial provider choice, dataset schema/analysis method, auth strategy, storage/retention rules, and evidence scoring design.

## 7. Definition of done for a phase

- Requirements and affected traceability rows updated.
- Complete working files checked in; no core path represented by pseudocode or fake provider behavior.
- Relevant automated checks run and results reported.
- Error behavior, operational configuration, and data provenance documented.
- Risks, limitations, and remaining work stated.
- Scientific output labels and human review boundaries preserved.
