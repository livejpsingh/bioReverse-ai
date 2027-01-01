# Acceptance criteria and requirements traceability

**Status:** Initial baseline, version 0.1  
**Date:** 2027-01-01

## 1. Acceptance principles

- A requirement is accepted only with recorded evidence. “Implemented” is not the same as “validated.”
- Thresholds for scientific and AI evaluations must be set using a labeled benchmark before evaluating the release; avoid selecting thresholds after seeing results.
- External provider availability and licensing are documented dependencies.
- No clinical efficacy, compliance, or production readiness claim is permitted without independent evaluation appropriate to that claim.

## 2. Phase gates

| Gate | Acceptance criteria | Evidence |
|---|---|---|
| G0 Planning baseline | Scope, assumptions, architecture, risks, and requirements have owners/reviewers; open decisions are recorded | This docs set and review record |
| G1 Engineering foundation | Clean checkout follows documented setup; app health endpoints work; database migration applies; configuration rejects unsafe/missing required settings | Run log, migration result, configuration tests |
| G2 Retrieval | At least one official API connector returns valid normalized records; all available provenance fields persist; unknowns remain unknown; retries are bounded/idempotent; rate limits and partial failures are visible | Connector integration tests, fixtures, provider terms note |
| G3 Analysis | Dataset validation rejects invalid inputs; valid benchmark produces reference-consistent effect estimates and corrected p-values within predeclared numerical tolerance; run manifest is complete | Benchmark specification and test results |
| G4 Evidence and hypothesis | All cited IDs resolve to retrieved records; unsupported claims are flagged; association/causation/speculation labels are tested; unsafe/prescriptive outputs cannot pass gate | Labeled evaluation set, adversarial cases, gate results |
| G5 Human review/report | Required report sections exist or are explicitly unavailable; report carries source, method, uncertainty, version, and review status; reviewer rationale is auditable | End-to-end workflow record and report fixture |
| G6 Pilot security/operations | OIDC/access controls, tenant isolation, encryption, retention, backups/restore, alerts, dependency scans, incident/runbooks, accessibility, and measured workload targets reviewed and accepted | Independent review, test/scan artifacts, restore drill, SLO evidence |

## 3. Traceability matrix

Status values at baseline: **Planned**. Update with implementation reference and validation artifact per phase.

| Requirement IDs | Capability | Design location | Planned phase | Acceptance evidence |
|---|---|---|---|---|
| FR-001–004 | Workspace, access, tenant model | Architecture §§3–4, SRS §2 | 1, 6 | API/UI tests; cross-tenant negative tests |
| FR-010–015 | Connectors and provenance | Architecture §§2–4, SRS §2 | 2 | Connector contract/integration and provenance checks |
| FR-020–025 | Evidence, epistemic status, scoring, graph-ready entities | Architecture §§4–5, SRS §2 | 4 | Evidence fixtures, label and score explanation checks |
| FR-030–033 | Dataset QC and reproducible statistics | Architecture §4, SRS §2 | 3 | Invalid input checks; independent numerical benchmark |
| FR-034–036 | Hypothesis, critic, safety gates | Architecture §§3,5, Roadmap §3 | 4 | Citation/safety adversarial benchmark |
| FR-040–044 | Human review and reports | Architecture §§4–5 | 5 | End-to-end review and report regeneration |
| FR-050–052 | Audit and versioning | Architecture §§3,9 | 1,5,6 | Audit completeness and version lineage tests |
| NFR-001–002 | Security and privacy | Architecture §3, Risk R-07–10 | 1,6 | Threat review, scans, access tests, data inventory |
| NFR-003–004 | Reliability and reproducibility | Architecture §§4–5, Risk R-11,13 | 2–3,6 | Failure/retry checks, repeat-run comparison |
| NFR-005–006 | Explainability and performance | Architecture §§4,10 | 3–6 | Report provenance audit; representative load benchmark |
| NFR-007–010 | Accessibility, observability, portability, maintainability | Architecture §§4,10 | 1,6 | Accessibility review, telemetry, clean setup, CI evidence |

## 4. MVP release checklist

- [ ] One official literature connector is operational and its data policy is documented.
- [ ] At least one public/synthetic dataset is documented and versioned.
- [ ] Analysis benchmark and numerical tolerances are predeclared.
- [ ] Source records, claims, analysis outputs, hypotheses, review decisions, and report versions are linked.
- [ ] Citation checks, uncertainty labels, safety gates, and human review work end to end.
- [ ] No unvalidated medical advice or personal dosage generation is exposed.
- [ ] Automated checks and manual scientific review results are recorded.
- [ ] Known limitations and residual risks are published with the release.
