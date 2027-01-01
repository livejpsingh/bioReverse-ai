# Implementation design details

**Status:** Planning baseline; API and data design are subject to implementation review  
**Version:** 0.1  
**Date:** 2027-01-01

## 1. API contract baseline

All application routes use `/api/v1`. JSON request/response schemas are generated through FastAPI/OpenAPI. Errors use a stable envelope with a machine-readable code, safe user-facing message, request ID, and optional field errors. Do not return provider secrets, raw stack traces, or unfiltered provider responses.

| Operation | Initial contract | Key controls |
|---|---|---|
| Health | `GET /health` | No dependency details or secrets in public response |
| Literature search | `GET /api/v1/literature/search?q=...&page_size=...` | Query and page size bounds, provider timeout, normalized results, retrieval timestamp, 502 on provider failure; bounded retries remain to be added |
| Differential analysis | `POST /api/v1/analysis/differential` | JSON numeric arrays per feature for reference/comparison, identical feature sets, at least two finite observations per group, effect and uncertainty, BH correction |
| Workspace create/read | `POST /api/v1/workspaces`, `GET /api/v1/workspaces/{id}` | Authenticated owner/tenant check, audit event |
| Dataset import and analysis | `POST /api/v1/workspaces/{id}/datasets`, `GET /api/v1/workspaces/{id}/datasets`, `POST /api/v1/workspaces/{id}/datasets/{dataset_id}/analysis/differential` | JSON sample table, exactly two groups, unique IDs, complete finite feature values, SHA-256 and quality summary |
| Workflow start/status | `POST /api/v1/workspaces/{id}/research-runs`, `GET /api/v1/jobs/{id}` | Idempotency key, bounded resources, explicit state and failure reason |
| Hypothesis review | `POST /api/v1/hypotheses/{id}/review` | Reviewer role, reason required, version check, audit event |
| Report | `POST /api/v1/reports`, `GET /api/v1/reports/{id}` | Snapshot of source IDs, run IDs, method versions, and review status |

The literature, workspace, analysis, dataset, hypothesis, review, and report operations are implemented in the local prototype. Authentication, organization-scoped authorization, async jobs, and the remaining hardening controls are not implemented. OpenAPI from the running service is the executable contract.

## 2. Logical database schema and migration sequence

Use UUID primary keys and UTC timestamps. Include `organization_id` on tenant-owned rows. Use foreign keys and unique constraints to enforce lineage. Suggested initial tables:

| Table | Important fields / constraints |
|---|---|
| `organizations` | `id`, `name`, `created_at`, `status` |
| `users` | `id`, OIDC `issuer` + `subject` unique pair, display name, status; avoid storing credentials |
| `memberships` | organization/user IDs, role, unique organization-user pair |
| `workspaces` | organization ID, name, disease module key, question, structured context, owner, timestamps, archive state |
| `source_records` | provider, provider ID, source URL, DOI, publication date, retrieved time, dataset version, status, content hash, normalized metadata; unique provider/provider ID/version as applicable |
| `datasets` | workspace ID, name, JSON sample table, checksum, format version, validation/quality summary; file/object storage is a later capability |
| `claims` | workspace ID, text, epistemic status enum, author/type, created version |
| `evidence_links` | claim ID, source-record or analysis-run ID, relationship (supports/contradicts/context), excerpt locator, reviewer status |
| `analysis_runs` | dataset ID, method/version, config JSON, input checksum, environment manifest, state, started/completed times, actor |
| `analysis_results` | run ID, feature ID, estimates, intervals, raw/corrected statistics, QC details; unique run/feature/method |
| `hypotheses` | workspace ID, statement, rationale, uncertainty, state, model/template version nullable |
| `hypothesis_evidence` | hypothesis ID, evidence-link ID, role, rationale |
| `review_decisions` | artifact ID/version, reviewer ID, decision, rationale, timestamp |
| `reports` | workspace ID, version, structured content, source/run lineage, status, renderer version, checksum |
| `audit_events` | organization ID, actor, action, target, timestamp, correlation ID, minimal metadata; append-only policy |
| `connector_runs` | provider, query hash, timing, counts, status, error category, retry count |

Migration order: identity/org and workspaces → provider records/connectors → datasets and analysis → claims/evidence/hypotheses → review/reports → audit and operational indexes. Use explicit migrations and reversible schema changes where possible. Do not persist full text/abstracts or provider payloads unless terms permit; retain source links and identifiers regardless.

## 3. Security threat model summary

### Assets

Organization/workspace content, research hypotheses, source snapshots, credentials, analysis artifacts, audit records, model prompts/results, and service availability.

### Threat actors and trust assumptions

External attacker, malicious/compromised user, malicious source text, compromised dependency/provider, curious insider, and accidental operator error. Browser input, provider responses, uploaded files, and retrieved article text are untrusted. Model output is untrusted. Identity provider and cloud services are dependencies requiring separate assurance.

### Main attack paths and controls

| Threat | Primary controls | Verification |
|---|---|---|
| Cross-tenant IDOR | Central authorization checks, organization-scoped repositories, tenant ID propagated to jobs/storage, deny-by-default roles | Negative tests across routes, jobs, exports, and objects |
| Prompt injection / tool misuse | Treat retrieved content as data, no broad tools, allowlisted citations, schema validation, output gate | Adversarial source-text benchmark |
| Malicious uploads / parser abuse | MIME and schema checks, size limits, safe parsers, isolated worker, resource quotas | Fuzz and boundary tests |
| Credential leakage | Secret manager, short-lived least-privilege credentials, log redaction, no committed `.env` | Secret scanning and configuration review |
| API abuse / resource exhaustion | Rate limits, query and page-size bounds, concurrency limits, timeouts, bounded retries | Load and abuse tests |
| Supply-chain compromise | Dependency pin/review, vulnerability scanning, image scanning, provenance/signing where supported | CI artifact and exception review |
| Audit tampering | Append-only application interface, restricted DB role, separate retention/backup controls | Privilege and tampering tests; external anchoring for high assurance |
| Data loss or unauthorized retention | Backups, restore drills, deletion workflow, retention classes, documented backup expiry | Restore and deletion exercise |
| Scientific integrity failure | Input hashes, versioned methods, provenance chain, reviewer history | Reproducibility and lineage audit |

This is a starting threat model, not a completed penetration test or compliance assessment. Before sensitive-data deployment, conduct a formal threat model and privacy impact assessment with accountable security/privacy owners.

## 4. Scientific validation framework

1. **Data validation:** accession/source, license, tissue/cell context, organism, group definitions, units, platform, missingness, duplicates, batch variables, and sample independence.
2. **Method pre-specification:** record analysis question, contrast, inclusion criteria, normalization, statistical test, assumptions, effect measure, interval, multiplicity family/correction, exclusion rules, and software versions before examining results.
3. **Statistical checks:** known-answer synthetic fixtures; edge cases; comparison to an independent implementation; type I error/power simulations as relevant; effect-size and interval coverage checks; multiple-testing benchmark.
4. **Biological checks:** gene identifier and species mapping, tissue relevance, pathway database version, independent evidence, and known limitations. Avoid treating pathway membership as causal proof.
5. **AI evidence checks:** claim-level citation existence, citation entailment/support adjudication, contradiction recall, uncertainty calibration, prompt-injection robustness, and safety rejection. Human-labeled sets should include disagreement adjudication.
6. **Reproducibility:** retain source version/hash when allowed, data checksum, code revision, parameters, environment lockfile, random seed where relevant, and output checksum. Record provider retrieval timestamp and mutable-status caveats.
7. **Independent review:** biostatistician and domain scientist review methods/results; clinical expert reviews only if clinical framing is introduced. A human reviewer cannot substitute for missing evidence.

Release acceptance requires a benchmark specification with numeric thresholds chosen before evaluation, results by test category, failure analysis, and documented scope limits. Passing software tests alone is not scientific validation.

## 5. Operations, monitoring, and recovery plan

- **Local:** Compose for API, UI, PostgreSQL, and optional S3-compatible storage. Provide synthetic fixtures only.
- **Pilot:** managed database and object storage, OIDC, TLS, secret manager, encrypted backups, centralized logs/metrics/traces, dependency scanning, and runbooks.
- **Signals:** request latency/error rate, job duration/state age, connector response/error/rate-limit counts, analysis failures, queue depth, database/object-store health, auth denials, and audit pipeline health. Avoid logging abstracts or research-sensitive content by default.
- **Backup/recovery:** define RPO/RTO per deployment, automated backups, point-in-time recovery where supported, periodic restore drills, and documented ownership. Set retention only after legal/provider requirements are reviewed.
- **Incident response:** severity matrix, containment, credential rotation, evidence preservation, user/organization notification path, and post-incident review. Privacy or security incidents follow deployment-specific legal duties.
- **Capacity:** benchmark representative literature searches, dataset sizes, concurrent analyses, report sizes, and user concurrency before setting service-level objectives or selecting worker count.

## 6. Infrastructure cost estimation method

No defensible currency estimate can be made before hosting region, cloud/provider, user count, dataset size, job volume, retention, availability target, and LLM usage are selected. Produce low/expected/high monthly scenarios before pilot using current provider quotes and these cost lines: compute (API, frontend, workers), PostgreSQL, object storage and requests, egress, logs/metrics/traces, backup retention, identity provider, LLM tokens, vulnerability/security tooling, and engineering operations. Include assumptions, currency/date, volume drivers, and sensitivity to full-text retention and model use. Avoid production sizing claims from the local Compose setup.

## 7. Developer and user documentation plan

Developer docs must cover setup, environment variables, migrations, architecture, connector authoring, analysis method contracts, test commands, API schema, release workflow, and troubleshooting. User docs must cover workspace creation, literature review, dataset requirements, analysis interpretation, evidence labels, uncertainty, human review, report export, and prohibited medical/personal use. Every scientific screen and report must explain that evidence scores and model confidence are not clinical-success probabilities.
