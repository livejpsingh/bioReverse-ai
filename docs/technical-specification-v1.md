# BioReverse AI — Complete Technical Project Documentation

**Document Version:** 1.0.0

**Status:** Architecture & Design Specification (Pre-Implementation)

**Primary Initial Module:** Androgenetic Alopecia (AGA) & Hair Follicle Reverse Engineering

---

## 1. Product Requirements Document (PRD)

### 1.1 Vision & Scope

**BioReverse AI** is an evidence-first, multi-agent scientific discovery and healthcare research intelligence platform. Unlike conversational chatbots, it executes reproducible computational biology pipelines, validates citations and study designs against primary databases, models disease mechanisms in a knowledge graph, and generates explainable, uncertainty-quantified research hypotheses under strict human-in-the-loop governance.

### 1.2 Target Personas

* **Computational Biologists & Bioinformaticians:** Run differential expression, pathway enrichment, and single-cell analysis across public datasets (GEO, Ensembl, Reactome).
* **Translational / Healthcare Researchers:** Synthesize literature, compare clinical trial outcomes, identify contradictory findings, and draft validation protocols.
* **Principal Investigators (PIs) & Scientific Reviewers:** Audit AI-generated hypotheses, verify evidence scoring components, and approve/reject research reports before export.
* **Platform & Security Administrators:** Manage tenant isolation, RBAC, API rate limits, audit logs, and compliance posture (DPDP Act, GDPR, HIPAA where applicable).

### 1.3 Core Functional Requirements (FR)

* **FR-1 (Modular Data Connectors):** Automated, rate-limited ingestion from PubMed, Europe PMC, NCBI GEO, Ensembl, UniProt, Reactome, STRING, Open Targets, ClinicalTrials.gov, ChEMBL, and PubChem with full provenance logging.
* **FR-2 (12-Step Reverse-Engineering Engine):** Configurable workflow engine moving from healthy reference state definition to competing hypothesis generation and human review.
* **FR-3 (Multi-Agent Orchestration):** 10 specialized LangGraph agents with strict Pydantic input/output schemas and zero tolerance for fabricated citations.
* **FR-4 (Evidence Scoring Engine):** Transparent, multi-factor heuristic scoring separating *scientific evidence strength* from *model confidence*.
* **FR-5 (Domain Extensibility):** Plugin-based disease module architecture allowing new domains (e.g., Diabetes, Autoimmune, Oncology) without altering core backend/orchestration code.
* **FR-6 (Human-in-the-Loop Governance):** Immutable audit trails and mandatory qualified review gates before any finding is marked for external sharing or clinical consideration.

### 1.4 Non-Functional Requirements (NFR)

* **Reproducibility:** Every pipeline run logs container digest, Python/R package lockfile hash, dataset accession version, random seed, and LLM model/prompt version.
* **Performance:** Standard literature/graph queries under 2.5 seconds (p95); asynchronous batch bioinformatics jobs queued via Celery/Redis with real-time WebSocket progress updates.
* **Availability & Scalability:** Stateless FastAPI and Next.js containers supporting horizontal scaling; modular monolith initially to avoid premature microservice overhead.

---

## 2. System Architecture & Repository Structure

### 2.1 High-Level Architecture

BioReverse AI uses a **Modular Monolith + Async Worker** pattern. All domain logic resides inside clean module boundaries within a single deployable backend, backed by specialized data stores:

* **Frontend:** Next.js (App Router), React, TypeScript, Tailwind CSS, Plotly (statistical/expression charts), Cytoscape.js (interactive biological networks).
* **API & Core Backend:** FastAPI, Pydantic v2, SQLAlchemy 2.0 (async).
* **AI Orchestration:** LangGraph state machines with a model-independent LLM adapter (`BaseLLMAdapter`) supporting OpenAI and self-hosted/alternative models.
* **Scientific Compute Worker:** Isolated Python workers (NumPy, Pandas, SciPy, Statsmodels, Scanpy, Biopython, PyTorch) plus optional R/Bioconductor sidecar container for DESeq2/edgeR.
* **Data Layer:**
  * **PostgreSQL + pgvector:** Relational metadata, users, audit logs, evidence scores, and vector embeddings for RAG.
  * **Neo4j:** Biological knowledge graph (Diseases, Genes, Proteins, Pathways, Follicle Subtypes, Interventions, Publications).
  * **Redis:** Caching, API rate-limiting, and Celery task broker.
  * **S3-Compatible Object Storage (MinIO/AWS S3):** Raw dataset archives, intermediate `.h5ad`/CSV matrices, and exported PDF reports.

### 2.2 Repository Structure

```text
bioreverse-ai/
├── docker-compose.yml
├── Makefile
├── .github/
│   └── workflows/
│       ├── ci.yml                  # Linting, unit, contract, security scans
│       └── cd.yml                  # Container build & staging deploy
├── infra/
│   ├── terraform/                  # VPC, RDS, S3, EKS (when justified by scale)
│   └── observability/              # Prometheus, Grafana, OpenTelemetry configs
├── docs/
│   ├── prd.md
│   ├── srs.md
│   ├── threat-model.md
│   └── scientific-validation-framework.md
├── backend/
│   ├── pyproject.toml
│   ├── alembic/                    # Database migrations
│   ├── app/
│   │   ├── main.py                 # FastAPI entrypoint
│   │   ├── core/                   # Config, security, OIDC, RBAC, logging
│   │   ├── db/                     # Postgres, Neo4j, Redis, S3 session managers
│   │   ├── models/                 # SQLAlchemy ORM models
│   │   ├── schemas/                # Pydantic v2 API & agent contracts
│   │   ├── api/v1/                 # REST & WebSocket routers
│   │   ├── connectors/             # PubMed, GEO, Ensembl, UniProt, Reactome...
│   │   ├── agents/                 # LangGraph state graph & 10 specialized agents
│   │   │   ├── graph.py
│   │   │   ├── llm_adapter.py
│   │   │   └── nodes/              # Retrieval, Validation, Bioinfo, Stats, Critic...
│   │   ├── engines/
│   │   │   ├── reverse_eng.py      # 12-step configurable workflow engine
│   │   │   └── evidence_score.py   # Multi-component scoring engine
│   │   ├── modules/                # Pluggable disease modules
│   │   │   └── hair_follicle/      # AGA module (frontal vs occipital, DHT, Wnt...)
│   │   ├── workers/                # Celery tasks for bioinformatics & reports
│   │   └── services/               # Audit logger, PDF report generator
│   └── tests/
│       ├── unit/
│       ├── integration/
│       ├── statistical/            # Synthetic ground-truth validation tests
│       └── evaluation/             # Hallucination & citation verification benchmarks
└── frontend/
    ├── package.json
    ├── next.config.ts
    └── src/
        ├── app/                    # Next.js App Router pages (dashboard, workspace...)
        ├── components/             # Plotly charts, Cytoscape graph, Evidence badges
        ├── lib/                    # API client, auth helpers, types
        └── styles/                 # Tailwind config, accessible light/dark themes
```

---

## 3. Database Schema Design

### 3.1 PostgreSQL + pgvector (Core Relational Schema)

Key tables enforcing tenant isolation (`org_id`) and full provenance:

* **`organizations` & `users`:** `id`, `name`, `oidc_subject`, `role` (`admin`, `pi_reviewer`, `researcher`, `viewer`), `created_at`.
* **`research_projects`:** `id`, `org_id`, `disease_module` (e.g., `hair_follicle_aga`), `title`, `status`, `current_workflow_step` (1–12), `created_by`.
* **`scientific_records`:** `id`, `org_id`, `source_db` (`pubmed`, `geo`, `clinicaltrials`, etc.), `accession_id`, `doi`, `url`, `title`, `publication_date`, `retrieved_at`, `dataset_version`, `raw_hash_sha256`, `retraction_status`, `embedding vector(1536)`.
* **`analysis_runs`:** `id`, `project_id`, `pipeline_name`, `parameters_json`, `software_versions_json`, `random_seed`, `artifact_s3_uri`, `status`, `executed_at`.
* **`evidence_scores`:** `id`, `claim_id`, `study_quality`, `sample_size_score`, `stat_significance_score`, `effect_size_score`, `replication_score`, `bio_relevance`, `clinical_relevance`, `confounding_penalty`, `contradiction_penalty`, `publication_bias_risk`, `safety_uncertainty`, `composite_strength_band` (`low`, `moderate`, `high`), `model_confidence`, `explanation_md`.
* **`hypotheses`:** `id`, `project_id`, `statement`, `classification` (`correlation`, `causation_candidate`, `speculative`, `experimentally_demonstrated`), `supporting_record_ids`, `contradicting_record_ids`, `review_status` (`draft`, `pending_review`, `approved`, `rejected`).
* **`audit_logs` (Append-Only / Immutable):** `id`, `org_id`, `actor_id`, `action`, `resource_type`, `resource_id`, `payload_hash`, `timestamp`, `ip_address`.

### 3.2 Neo4j (Biological Knowledge Graph Schema)

* **Node Labels:** `:Disease`, `:AnatomicalSite` (e.g., *Frontal Scalp*, *Occipital Scalp*, *Beard*), `:CellType` (e.g., *Dermal Papilla Cell*), `:Gene`, `:Protein`, `:Pathway` (e.g., *Wnt/β-catenin*, *TGF-β*), `:Compound`, `:Intervention`, `:Publication`, `:Hypothesis`.
* **Core Relationships:**
  * `(:Gene)-[:ENCODES]->(:Protein)`
  * `(:Protein)-[:PARTICIPATES_IN]->(:Pathway)`
  * `(:Compound)-[:BINDS_TO {source_db, evidence_id}]->(:Protein)`
  * `(:Pathway)-[:DYSREGULATED_IN {direction, log2fc, padj, dataset_id}]->(:AnatomicalSite)`
  * `(:Publication)-[:SUPPORTS | CONTRADICTS {study_design, sample_size}]->(:Hypothesis)`

---

## 4. API Specifications (REST v1 Summary)

All endpoints require `Authorization: Bearer <OIDC_JWT>` and enforce `org_id` tenant scoping.

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/api/v1/projects` | Create a new disease research project (e.g., `disease_module: "hair_follicle_aga"`). |
| `POST` | `/api/v1/projects/{id}/workflow/run` | Trigger or resume a step (1–12) in the Reverse-Engineering Engine. |
| `GET` | `/api/v1/records/search` | Hybrid lexical + `pgvector` semantic search across verified scientific records. |
| `POST` | `/api/v1/connectors/ingest` | Queue asynchronous ingestion from PubMed, GEO, Reactome, or ClinicalTrials.gov. |
| `POST` | `/api/v1/analysis/differential-expression` | Queue Scanpy/SciPy/DESeq2 comparison (e.g., frontal vs. occipital dermal papilla). |
| `GET` | `/api/v1/graph/subgraph` | Return Cytoscape.js-compatible JSON subgraph centered on a gene, pathway, or disease. |
| `GET` | `/api/v1/hypotheses/{id}/evidence` | Retrieve full evidence score breakdown, supporting records, and contradicting studies. |
| `POST` | `/api/v1/hypotheses/{id}/review` | Qualified human reviewer approves/rejects a hypothesis (writes to immutable audit log). |
| `POST` | `/api/v1/reports/generate` | Generate citation-backed scientific report in Markdown, JSON, and PDF formats. |

---

## 5. AI Multi-Agent Architecture (LangGraph)

The orchestration layer executes a deterministic-first **LangGraph state machine** where every transition is validated via Pydantic schemas:

```text
[Research Retrieval] → [Evidence Validation] → [Bioinformatics] → [Statistical Analysis]
                                                                           ↓
[Report Generation] ← [Safety & Compliance] ← [Scientific Critic] ← [Knowledge Graph & Hypothesis]
                                                       ↑
                                          (Reject / Loop if unsupported)
```

1. **Research Retrieval Agent:** Queries modular connectors using structured MeSH/HGNC terms; stores raw provenance.
2. **Evidence Validation Agent:** Checks DOI resolution, retraction databases, study design, sample size (n), conflicts of interest, and peer-review status. Drops unverified claims.
3. **Bioinformatics Agent:** Executes differential gene expression, pathway enrichment (GSEA/Reactome), and cell-type marker analysis via sandboxed Python/R tools.
4. **Statistical Analysis Agent:** Enforces multiple-testing correction (Benjamini-Hochberg FDR), effect-size estimation (e.g., Cohen's d, log₂FC), confidence intervals, and reproducibility checks.
5. **Knowledge Graph Agent:** Extracts typed entity-relation triples with mandatory `accession_id` anchors and writes them to Neo4j.
6. **Hypothesis Generation Agent:** Synthesizes verified findings into falsifiable hypotheses, explicitly tagging whether each link is *correlational*, *causal candidate*, *speculative*, or *experimentally demonstrated*.
7. **Evidence Review Agent:** Summarizes published clinical trials and intervention mechanisms without generating personalized dosages or prescriptions.
8. **Scientific Critic Agent:** Actively searches for contradictory evidence, confounders (e.g., age, sex, biopsy site mismatch), and logical leaps (e.g., assuming pathway reversal automatically reverses miniaturization).
9. **Safety & Compliance Agent:** Filters out unsupported treatment claims, unsafe synthesis instructions, personal experimentation guidance, and PII/PHI leakage.
10. **Report Generation Agent:** Compiles the final 18-section structured scientific report with inline citation anchors.

---

## 6. First Module: Hair Follicle Reverse Engineering (AGA)

The `hair_follicle_aga` plugin implements the 12-step reverse-engineering workflow specifically configured to analyze:

* **Anatomical Paradox Comparisons:** Frontal (androgen-sensitive) vs. occipital (androgen-resistant) scalp follicles, and beard (androgen-stimulated) vs. scalp (androgen-miniaturized) dermal papilla cells.
* **Core Signaling Axes:** Androgen receptor (AR) / DHT signaling, Wnt/β-catenin suppression, TGF-β1/β2-mediated apoptosis/catagen induction, perifollicular micro-inflammation, and oxidative stress markers.
* **Hair Cycle Dynamics:** Anagen shortening, telogen prolongation, dermal papilla cell senescence, and stress-associated shedding (e.g., cortisol/Gas6 axis).

---

## 7. Security, Governance & Compliance Blueprint

* **Identity & Access:** OAuth2/OIDC authentication with MFA enforcement; granular RBAC and PostgreSQL Row-Level Security (RLS) for strict organization tenant isolation.
* **Data Protection:** TLS 1.3 in transit; AES-256 encryption at rest (PostgreSQL, S3, backups); secrets managed via Vault/cloud KMS.
* **AI & Prompt Security:** Strict separation of retrieved scientific text (untrusted data context) and system instructions to mitigate prompt injection; regex and classifier guardrails on outputs.
* **Regulatory Alignment:** Architected to support data minimization, consent tracking, right to erasure, and auditability aligned with **India's DPDP Act**, **GDPR**, and **HIPAA** (where clinical PHI is introduced in future phases). *No regulatory certification is claimed prior to independent third-party audit.*

---

## 8. Risk Register

| Risk ID | Description | Severity | Mitigation Strategy |
| --- | --- | --- | --- |
| **R-1** | LLM hallucinates citations, DOIs, or statistics | Critical | Hard validation gate: every citation must resolve to a primary API record in PostgreSQL; numbers come exclusively from Python/R compute outputs. |
| **R-2** | Reversing-correlation fallacy in hypothesis generation | High | Scientific Critic Agent explicitly challenges causal assumptions; UI displays warning badges separating correlation from demonstrated causation. |
| **R-3** | Unsafe medical/dosage advice generated | Critical | Safety & Compliance Agent + mandatory human reviewer approval gate before export or clinical framing. |
| **R-4** | Prompt injection via malicious paper abstracts/metadata | High | Delimited data-only prompting, input sanitization, and sandboxed execution for bioinformatics workers. |
| **R-5** | Public dataset batch effects skewing differential analysis | Medium | Mandatory metadata checks, normalization, batch correction (e.g., Harmony/ComBat), and sensitivity checks logged in `analysis_runs`. |

---

## 9. Acceptance Criteria & Testing Strategy

To exit MVP and enter pilot evaluation, the platform must pass:

1. **Citation Verification Benchmark:** 100% of cited DOIs/accessions in generated reports resolve to actual ingested records with matching metadata hashes.
2. **Statistical Correctness Suite:** Automated tests comparing Statistical Analysis Agent outputs against known synthetic and published benchmark datasets (exact agreement on p-values, FDR, and log₂FC).
3. **End-to-End Vertical Slice:** Successful execution of the hair follicle workflow (`GEO/PubMed ingest → Evidence Validation → Differential Expression → Hypothesis Generation → Human Review → PDF/JSON Report`) inside Docker Compose.
4. **Security & Isolation Tests:** Automated checks confirming cross-tenant data access is blocked, RBAC enforces reviewer-only approvals, and OWASP/dependency vulnerability scans pass with zero critical findings.

---

## 10. Implementation Roadmap (24-Week Target)

* **Weeks 1–3 (Phase 1 — Foundation):** Monorepo setup, Docker Compose, PostgreSQL/`pgvector`, Neo4j, Redis, OIDC/RBAC, immutable audit log, and CI/CD pipelines.
* **Weeks 4–6 (Phase 2 — Scientific Data Integration):** Official connectors for PubMed, Europe PMC, NCBI GEO, Ensembl, UniProt, Reactome, and ClinicalTrials.gov with provenance tracking.
* **Weeks 7–10 (Phase 3 — AI Research Agents):** LangGraph orchestration, model-independent LLM adapter, Retrieval, Validation, Critic, and Safety agents with schema validation.
* **Weeks 11–14 (Phase 4 — Scientific Analysis Engine):** Sandboxed bioinformatics workers (Scanpy, Statsmodels, Biopython), Evidence Scoring Engine, and `hair_follicle_aga` module.
* **Weeks 15–18 (Phase 5 — Research Dashboard):** Next.js portal, Plotly expression charts, Cytoscape.js knowledge graph explorer, side-by-side evidence comparison, and human review workflow.
* **Weeks 19–24 (Phase 6 — Security & Validation):** Penetration testing, hallucination benchmarks, load testing, OpenTelemetry/Prometheus/Grafana observability, and demonstration report sign-off.
