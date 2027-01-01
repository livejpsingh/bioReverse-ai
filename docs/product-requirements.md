# Product requirements document

**Project:** BioReverse AI — Scientific Discovery and Healthcare Research Intelligence Platform  
**Status:** Planning baseline  
**Version:** 0.1  
**Date:** 2027-01-01

## 1. Product vision

BioReverse AI helps qualified researchers organize and analyze scientific literature and public biological datasets, inspect competing explanations, identify evidence gaps, and formulate hypotheses that can be independently tested. It is a research-support platform, not an autonomous physician, diagnostic system, or prescribing tool.

## 2. Users and jobs

- **Researcher / computational biologist:** find relevant literature and datasets, compare study methods and results, run reproducible analyses, and track hypotheses.
- **Scientific reviewer:** inspect provenance, methods, uncertainty, contradictory evidence, and whether a claim is supported by its citations.
- **Organization administrator:** manage users, roles, access, retention, and audit records.
- **Platform operator:** monitor connector health, job execution, resource use, and security events without gaining unnecessary access to research content.

## 3. Product outcomes

1. A researcher can start a disease workspace with a clearly scoped research question.
2. Literature and dataset records can be discovered and stored with source provenance.
3. Claims can be traced to source records and reviewed for study design, limitations, publication status, and contradictions.
4. A reproducible analysis can report effect sizes, uncertainty, and multiplicity handling where appropriate.
5. Hypotheses are labeled by evidence basis and epistemic status, assigned uncertainty, and routed to human review.
6. A structured report can be regenerated from versioned inputs and methods.

## 4. Initial domain module: hair follicle biology

The demonstration workspace addresses androgenetic alopecia and related hair follicle biology, including frontal versus occipital scalp, beard versus scalp, genetic susceptibility, androgen receptor and DHT-associated miniaturization, Wnt/β-catenin, TGF-beta, inflammation, oxidative stress, dermal papilla cells, hair-cycle regulation, and stress-associated shedding.

These are research topics, not assumptions that any listed mechanism is causal in a particular person or that reversing a measured change reverses disease. The module must distinguish tissue, cell type, sex, age, assay, and study context where the source provides them.

## 5. Scope

### MVP

- Disease research workspace and research question.
- Literature retrieval through at least one working official public API connector, with adapter interfaces for additional sources.
- Provenance-rich records and citation/source links.
- Evidence review fields and explicit unknown values.
- Import of a documented, public or synthetic tabular dataset; schema and quality checks.
- A narrow, reproducible differential-analysis workflow with effect sizes, confidence intervals where applicable, and multiple-testing correction.
- Evidence-backed hypothesis drafting with clearly marked computational/AI-generated status and citations limited to retrieved records.
- Scientific critic and safety checks as deterministic validation steps; model assistance is optional and cannot bypass them.
- Human review queue, structured research report, audit trail, and export.
- Local development environment and documented configuration.

### Later releases

Additional scientific connectors; knowledge graph; pathway enrichment; richer gene expression and single-cell analysis; study comparison UI; organization tenancy and OIDC; immutable external audit storage; advanced red-team and hallucination benchmarks; deployment automation and operational dashboards; independently assessed regulatory/privacy controls.

### Out of scope

- Diagnosis, triage, individualized risk prediction, treatment selection, or personal dosage advice.
- Automated prescribing or claims that a hypothesis is a proven intervention.
- Ingestion of identifiable patient data in the initial release.
- Fabrication or silent completion of missing scientific information.
- Clinical decision support claims or regulatory certification claims.

## 6. Core user journey

1. Create a workspace and state a research question, target population/model, tissue, and comparison.
2. Retrieve literature and datasets; inspect source, retrieval date, access/license notes, and identifiers.
3. Review evidence records, study characteristics, and validation flags.
4. Run an analysis against a selected dataset and immutable configuration; inspect QC, statistics, and reproducibility details.
5. Draft competing hypotheses from verified records and analysis outputs. Each statement links to supporting and contradictory evidence and is tagged as established observation, association, causal evidence, or speculation.
6. A qualified reviewer records approval, rejection, or requested revision with rationale.
7. Generate a versioned report with methods, results, evidence, uncertainty, limitations, safety considerations, references, and validation needs.

## 7. Required report contents

Research question; executive summary; scientific background; data sources; dataset quality; methodology; statistical findings; biological interpretation; supporting evidence; contradictory evidence; hypotheses; prospects; uncertainty; safety considerations; limitations; independent validation requirements; references; reproducibility information.

## 8. Product quality principles

- Evidence is inspectable, cited, and time/version aware.
- Missing evidence and missing metadata are shown as missing.
- Statistical significance is not treated as biological or clinical importance.
- Evidence strength is not model confidence and neither is a probability of clinical success.
- AI output is visibly labeled and reviewed before inclusion in a final report.
- Research history records who or what changed an artifact and when.
- Interface language remains understandable and accessible on desktop and mobile.

## 9. Product success measures

For the MVP, measure connector record validity, source-link resolution, analysis reproducibility, citation support rate on a curated benchmark, safety evaluation pass rate, and time to produce a reviewable report. Set numeric thresholds from a labeled benchmark before declaring a phase accepted; do not make performance claims without measured results.
