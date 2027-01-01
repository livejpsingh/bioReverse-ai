# Software requirements specification

**Status:** Planning baseline, version 0.1  
**Date:** 2027-01-01

## 1. System boundary

BioReverse AI comprises a web client, API, asynchronous research/analysis jobs, provider connectors, persistence, and report/export services. External scientific providers remain authoritative for their records. The platform stores snapshots and provenance subject to provider terms; it must not imply that a cached record is the newest version.

## 2. Functional requirements

### Workspaces and access

- **FR-001** Create, view, update, archive, and search research workspaces.
- **FR-002** Store research questions and structured biological context without implying diagnosis of a user.
- **FR-003** Enforce role-based permissions for workspace access, review, administration, and audit viewing.
- **FR-004** Isolate organization data at every query and background-job boundary before multi-tenant use.

### Retrieval and provenance

- **FR-010** Provide a connector interface for literature, datasets, genes/proteins, pathways, targets, compounds, and trials.
- **FR-011** MVP shall implement at least one operational official API connector; other named sources (PubMed, Europe PMC, NCBI GEO, Ensembl, UniProt, Reactome, STRING, Open Targets, ClinicalTrials.gov, ChEMBL, PubChem) are planned adapters, not assumed complete.
- **FR-012** Store provider, provider identifier/accession, canonical source URL, DOI when supplied, publication/release date when supplied, retrieval timestamp, dataset version when supplied, license/attribution metadata when supplied, and raw-response/content hash where permitted.
- **FR-013** Preserve unavailable fields as unknown and record connector errors and partial results.
- **FR-014** Enforce provider rate limits, retry/backoff, timeouts, and attribution requirements.
- **FR-015** Detect duplicate source records without losing source-specific identifiers or provenance.

### Evidence and knowledge

- **FR-020** Represent claims separately from source records and link each claim to supporting, contradicting, or contextual evidence.
- **FR-021** Capture study type/design, sample size, population/model, methods, limitations, conflicts, publication/retraction status, and verification status when available.
- **FR-022** Distinguish correlation, causal inference, experimental demonstration, and speculation; do not upgrade status without evidence.
- **FR-023** Compute a transparent heuristic evidence profile with visible components; do not label it a clinical-success probability.
- **FR-024** Store model confidence independently from evidence profile.
- **FR-025** Provide a graph-ready domain model for disease, phenotype/symptom, gene, protein, pathway, publication, dataset, intervention, claim, and hypothesis.

### Analysis and hypotheses

- **FR-030** Validate dataset format, metadata, identifier mapping, missingness, duplicates, and analysis prerequisites before execution.
- **FR-031** Version analysis inputs, code/method, parameters, environment, and outputs.
- **FR-032** Report effect size, uncertainty, test, assumptions/QC, sample counts, and multiple-testing correction where applicable.
- **FR-033** Reject or mark analyses that fail prerequisites; never silently substitute values or fabricate observations.
- **FR-034** Generate hypotheses only from supplied evidence and analysis artifacts, with traceable citations and uncertainty.
- **FR-035** Generate competing explanations and request independent validation; do not assume reversal of an observed change is therapeutic.
- **FR-036** Run safety and scientific-critic checks before a hypothesis or report can be submitted for review.

### Review and reports

- **FR-040** Provide a human review queue with reviewer, timestamp, decision, and rationale.
- **FR-041** Require human approval before an output can be represented as clinically actionable; MVP outputs remain research-only.
- **FR-042** Generate structured HTML/JSON reports and, when implemented, PDF exports from versioned records.
- **FR-043** Include all required report sections and distinguish verified evidence, computational findings, AI hypotheses, and clinically validated outcomes.
- **FR-044** Preserve report version and links to input artifacts; corrections create a new version.

### Audit and administration

- **FR-050** Record security-relevant and research-artifact create/update/delete/review events with actor, time, action, target, and request/job correlation ID.
- **FR-051** Support retention and deletion policies that account for legal holds, provider terms, backups, and audit requirements.
- **FR-052** Track dataset, model, prompt/template, and analysis versions.

## 3. Nonfunctional requirements

- **NFR-001 Security:** TLS in transit; managed encryption at rest in hosted deployments; secrets from a secret manager; least privilege; validated inputs; rate limits; dependency scanning.
- **NFR-002 Privacy:** initial release uses public, de-identified, or synthetic data only. Minimize collected personal data and document retention/deletion.
- **NFR-003 Reliability:** connector and job failures are visible, bounded, retry-safe, and do not create duplicate artifacts on retry.
- **NFR-004 Reproducibility:** identical versioned inputs, code, parameters, and environment should reproduce analysis outputs within documented numerical tolerances.
- **NFR-005 Explainability:** report data provenance, methods, evidence components, model identity/version where applicable, and uncertainty.
- **NFR-006 Performance:** define workload and latency SLOs from an explicit benchmark before production sizing; do not imply unmeasured targets.
- **NFR-007 Accessibility:** semantic controls, keyboard navigation, contrast, responsive layouts, and accessible chart alternatives.
- **NFR-008 Observability:** structured logs, metrics, traces, job status, connector status, and alertable errors without leaking sensitive content.
- **NFR-009 Portability:** local Docker-based development and environment-configured provider/storage adapters.
- **NFR-010 Maintainability:** typed API contracts, modular domain packages, migrations, and automated checks.

## 4. Data entities (logical)

Organization, User, Role/Permission, Workspace, ResearchQuestion, SourceRecord, DatasetAsset, Claim, EvidenceLink, AnalysisRun, AnalysisResult, Hypothesis, ReviewDecision, Report, AuditEvent, ConnectorRun, Model/PromptVersion. Use stable internal IDs and provider-native IDs as separate fields.

## 5. External interfaces

- Web UI consumes versioned JSON APIs over HTTPS.
- Provider adapters use official public APIs and documented quotas/terms.
- File/data import accepts allowlisted formats with size limits and schema validation.
- The current MVP dataset import is JSON (`sample_id`, `group`, `features`) with exactly two groups, unique sample IDs, at least two samples per group, identical feature keys, and finite numeric values. CSV/file upload and biological metadata capture are not implemented.
- LLM provider is behind a model-independent interface; structured outputs are schema validated, and prompts treat retrieved content as untrusted input.
- Storage supports relational metadata, object blobs, and future vector/graph indexes. Derived indexes must be rebuildable from canonical records.

## 6. Constraints and open decisions

- Select initial literature API and its licensing/retention rules before coding its persistence behavior.
- Choose a supported Python and Node runtime based on deployment environment and package compatibility.
- Decide whether MVP needs PostgreSQL immediately or can begin with a local relational database; target production architecture remains PostgreSQL.
- Define benchmark datasets and thresholds before claiming scientific acceptance.
- Regulatory applicability, identity provider, hosting region, RPO/RTO, and retention periods require deployment-specific review.
