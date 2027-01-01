# System architecture

**Status:** Initial design baseline, version 0.1  
**Date:** 2027-01-01

## 1. Architecture approach

Begin with a modular monolith. Keep domain modules and provider adapters behind interfaces; run long retrieval/analysis work as jobs. This keeps the MVP operable without premature service distribution while leaving clear seams for scaling. PostgreSQL is the canonical metadata store. Object storage holds permitted source snapshots and analysis artifacts. Vector and graph indexes are derived/search projections, not sources of truth.

## 2. Context and data flow

```mermaid
flowchart LR
  Researcher[Researcher / reviewer] --> Web[Next.js research UI]
  Web --> API[FastAPI application]
  API --> Auth[OIDC provider / local dev auth]
  API --> DB[(PostgreSQL canonical records)]
  API --> Jobs[Job runner]
  Jobs --> Connectors[Provider connector adapters]
  Connectors --> Sources[PubMed / Europe PMC / GEO / other official APIs]
  Jobs --> Analysis[Validated bioinformatics and statistics]
  Jobs --> AI[LLM adapter: retrieval-grounded structured tasks]
  Analysis --> Objects[(S3-compatible artifact store)]
  AI --> Guard[Evidence, schema, critic, and safety gates]
  Connectors --> Guard
  Guard --> DB
  API --> Reports[Versioned report renderer/export]
  Reports --> Web
  API --> Telemetry[Logs, metrics, traces]
  Jobs --> Telemetry
```

## 3. Trust boundaries and safety gates

1. **Browser to API:** authenticate, authorize each object, validate input, limit request size/rate.
2. **API to external provider:** treat responses as untrusted; validate schemas, record provider provenance, observe quotas and license rules.
3. **Retrieved content to model:** retrieved text may contain prompt injection. Delimit as data, deny tool authority by default, provide only necessary context, require schema-constrained output, validate every citation against retrieved records, and run deterministic safety checks.
4. **Analysis execution:** accept allowlisted formats and operations, isolate jobs, constrain resources, and record immutable input/config hashes.
5. **Research output to human:** label evidence status and uncertainty. Human review is required before any clinically actionable representation; no treatment instruction generation exists in MVP.

## 4. Logical components

- **Web app:** workspace, literature search, dataset view, analysis result, hypothesis/review, report pages. Plotly/Cytoscape can be added when data views require them.
- **API/domain layer:** Pydantic contracts, authorization, workspace/evidence/hypothesis/report services, audit event creation.
- **Connector layer:** provider-specific clients and normalized records; connector policy for retries, quotas, attribution, and partial failures.
- **Workflow layer:** explicit states for retrieve → validate → analyze → hypothesize → critique/safety → human review → report.
- **Scientific layer:** input/QC validation, statistical methods, multiplicity control, pathway/domain extensions, reproducibility metadata.
- **AI adapter:** model-independent provider interface, prompt/version management, structured output validation, provenance-constrained retrieval.
- **Persistence:** PostgreSQL for canonical metadata; S3-compatible object store for permitted files and run artifacts; Redis only if measured queue/cache needs warrant it.
- **Observability/security:** structured audit trail, application logs, metrics, traces, dependency and image scanning, secret management.

## 5. Workflow state model

`draft → retrieval_running → evidence_ready → analysis_running → analysis_ready → hypothesis_draft → safety_checked → pending_human_review → approved_for_research_report | rejected | revision_requested → report_versioned`.

Failure states retain diagnostic information and permit idempotent retry. “Approved for research report” does not mean clinically validated. Any future clinically actionable state requires separate policy, regulatory, and qualified human governance review.

## 6. Proposed repository structure

```text
BioReverseAI/
├── docs/                         # Product, requirements, architecture, plans
├── backend/
│   ├── app/
│   │   ├── api/                  # FastAPI routes and contracts
│   │   ├── core/                 # Config, auth, errors, logging
│   │   ├── domain/               # Workspaces, evidence, hypotheses, reports
│   │   ├── connectors/           # Provider adapters and normalization
│   │   ├── workflows/            # Research job orchestration
│   │   ├── analysis/             # QC, statistics, bioinformatics
│   │   └── persistence/          # SQLAlchemy models, repositories, migrations
│   ├── tests/
│   └── pyproject.toml
├── frontend/
│   ├── app/                      # Next.js routes
│   ├── components/
│   ├── lib/                      # API client and shared types
│   └── package.json
├── data/                         # Synthetic fixtures only; no secrets or PHI
├── infra/                        # Compose, deployment templates, observability
├── scripts/
├── .github/workflows/
└── README.md
```

## 7. Initial technology choices

Use the requested stack where it serves the first slice: Next.js/React/TypeScript, Tailwind, FastAPI/Pydantic/SQLAlchemy, PostgreSQL, NumPy/Pandas/SciPy/statsmodels/Biopython as justified. Add LangGraph only if workflow complexity benefits from it; keep the orchestration interface model independent. Avoid adding Neo4j, pgvector, Redis, Kubernetes, Terraform, PyTorch, Scanpy, or R to MVP without a concrete use case and operational owner.

## 8. Initial API shape (illustrative)

- `POST /api/v1/workspaces`, `GET /api/v1/workspaces/{id}`
- `POST /api/v1/workspaces/{id}/literature-search` → job ID
- `GET /api/v1/jobs/{id}`
- `POST /api/v1/workspaces/{id}/datasets/import` → validation/job result
- `POST /api/v1/analysis-runs` and `GET /api/v1/analysis-runs/{id}`
- `POST /api/v1/hypotheses` and review decision endpoints
- `POST /api/v1/reports` and `GET /api/v1/reports/{id}`

Every endpoint must enforce authorization, validate tenant/workspace ownership, and create audit records for sensitive mutations. A formal OpenAPI contract is an implementation deliverable.

## 9. Data and migration strategy

Use normalized relational tables and explicit migrations. Store original provider IDs alongside normalized fields. Store dataset files by content hash with immutable run references. Keep provenance at the record and claim/evidence-link level. Design organization IDs into ownership relations even for single-organization MVP so later isolation does not depend on ad hoc filtering.

## 10. Deployment evolution

Local: Docker Compose for backend, frontend, PostgreSQL, and optional object storage. Pilot: managed PostgreSQL/object storage, OIDC, secret manager, TLS ingress, backups, centralized telemetry. Production scale: only introduce queue/cache, separate workers, graph/vector services, Kubernetes, or Terraform after workload, availability, and ownership needs are measured. Production readiness requires independent security, scientific, reliability, and operational acceptance.
