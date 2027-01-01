# Risk register

**Status:** Initial assessment, version 0.1  
**Date:** 2027-01-01

Ratings are initial qualitative planning judgments (Low / Medium / High), not measured residual risk. Reassess each phase and for each deployment.

| ID | Risk | Inherent | Mitigation / control | Owner | Evidence to close or reduce |
|---|---|---:|---|---|---|
| R-01 | AI fabricates, misattributes, or overstates findings | High | Citation-grounded generation, source-ID verification, claim/evidence separation, structured output validation, benchmark evaluation, human review | AI + scientific lead | Curated citation and claim support benchmark results |
| R-02 | Correlation or model output is presented as causation or treatment efficacy | High | Epistemic labels, report language rules, critic checks, no prescribing, independent validation gate | Scientific lead | Review protocol and evaluated examples |
| R-03 | Reverse-engineering assumes reversing a change reverses disease | High | Require competing hypotheses and validation rationale; state this limitation in workflow/report | Scientific lead | Review checklist and report audit |
| R-04 | Publication bias, weak studies, retractions, or contradictory evidence distort synthesis | High | Capture study design/status/conflicts/limitations; retrieve contradictory evidence; show unknowns; refresh source status | Evidence lead | Benchmark coverage and reviewer signoff |
| R-05 | Statistical misuse, confounding, pseudoreplication, or multiple testing | High | Predeclare methods, validate design, report effect/uncertainty, multiplicity correction, QC, independent numerical benchmarks | Biostatistician | Reference analysis comparison and protocol |
| R-06 | Dataset provenance, licensing, or attribution is mishandled | High | Official endpoints, terms review, license metadata, accession/version/source URL, retention rules | Data steward | Connector-specific data handling review |
| R-07 | Prompt injection in papers or dataset metadata influences tools or output | High | Treat retrieved text as untrusted, no default tool privileges, strict context boundaries, citation allowlist, red-team tests | Security + AI lead | Adversarial evaluation results |
| R-08 | Personal or sensitive health data exposure | High | Public/synthetic-only MVP, data minimization, access controls, encryption, retention/deletion, incident process | Security/privacy lead | Data flow review and access tests |
| R-09 | Tenant boundary failure exposes another organization’s data | High | Tenant ID in ownership model, centralized authorization, isolation tests at API/job/storage layers | Backend lead | Negative cross-tenant test evidence |
| R-10 | Credential or supply-chain compromise | High | Secret manager, least privilege, scanning, pin/review dependencies, signed/reproducible builds as feasible | DevOps/security | CI scan output and secret review |
| R-11 | Provider API changes, quotas, or downtime block workflows | Medium | Adapter interfaces, backoff, cache where licensed, partial-result states, connector health metrics | Integration lead | Failure-mode tests and runbook |
| R-12 | Stale records or retraction status are treated as current | Medium | Retrieval timestamps, refresh mechanism, status source and timestamp, report snapshot disclosure | Evidence lead | Staleness/retraction test cases |
| R-13 | Non-reproducible analysis due to mutable data/software | High | Content hashes, versioned parameters/code/environment, immutable run records, tolerances | Bioinformatics lead | Repeat-run comparison |
| R-14 | Broad architecture increases cost and operational burden | Medium | Modular monolith; add services only against measured need; cost and ownership review | Architect/DevOps | Phase decision records and workload data |
| R-15 | Accessibility or visualization obscures scientific meaning | Medium | Accessible alternatives, clear legends/scales, usability/accessibility review | Product/design | Checklist and user review |
| R-16 | Regulatory/privacy requirements are misapplied or falsely claimed | High | Deployment-specific legal/privacy assessment; no compliance claims before independent assessment | Organization owner | Written applicability assessment and audit |
| R-17 | Backup, deletion, or audit requirements conflict | Medium | Define retention classes, backup expiry, legal holds, deletion propagation, immutable event policy | Platform owner | Restore and deletion exercises |
| R-18 | Performance targets are guessed and infrastructure is over/under-sized | Medium | Define representative workload and SLOs before sizing; measure load | DevOps | Benchmark report |

## Risk review triggers

Review this register when adding personal data, a new external provider, a new model/tool capability, a clinically actionable workflow, a new deployment region, or a change to evidence scoring or analysis methods. High residual risks require a named owner and explicit acceptance by the responsible organization before deployment.
