# BioReverse AI project documentation

This documentation is the baseline for planning and reviewing BioReverse AI. It is written before implementation and does not claim that the system or any research conclusion is clinically validated, compliant, or production ready.

## Documents

| Document | Purpose |
|---|---|
| [Product requirements](product-requirements.md) | Users, outcomes, scope, safety boundaries, and product behavior |
| [Software requirements](software-requirements.md) | Functional and nonfunctional requirements with stable IDs |
| [System architecture](architecture.md) | Components, data flow, trust boundaries, deployment shape, and initial repository structure |
| [Development roadmap](development-roadmap.md) | Incremental implementation plan, MVP vertical slice, and phase exit criteria |
| [Risk register](risk-register.md) | Scientific, privacy, security, operational, and delivery risks with mitigations |
| [Acceptance criteria and traceability](acceptance-criteria.md) | Measurable phase gates mapped to requirements |
| [Implementation design details](implementation-design-details.md) | API contract baseline, logical data schema, security and scientific validation plans, operations, cost model, and documentation plan |
| [Technical specification v1.0.0](technical-specification-v1.md) | Consolidated v1.0.0 architecture, multi-agent workflow, Neo4j/pgvector schema, risk register, and 24-week roadmap |

## Baseline decisions

- Start as a modular monolith: FastAPI backend, Next.js frontend, PostgreSQL, and local object storage in development. Introduce Neo4j, Redis, Kubernetes, and cloud services only when demonstrated needs justify them.
- MVP uses public, open, or synthetic data only. Do not ingest identifiable patient records.
- Every imported scientific record carries source identifiers, retrieval time, and provenance. Unavailable metadata stays explicitly unknown; it is never inferred or fabricated.
- AI can summarize verified evidence and propose testable hypotheses. It cannot prescribe, claim clinical efficacy, or turn computational findings into established outcomes.
- Human review is mandatory before an output is labeled clinically actionable. The MVP does not create clinically actionable outputs.
- Evidence strength and model confidence are separate, explainable fields.
- The first demonstration domain is androgenetic alopecia and hair follicle biology. Domain knowledge belongs in a research module, not the core platform.

## Initial assumptions to revisit

1. The first release is a single-organization research prototype operated by trusted users.
2. Literature search and retrieval will use official provider APIs and respect each provider’s current terms, quotas, and license conditions.
3. MVP analysis starts with reproducible tabular expression data and transparent statistical methods. Single-cell workflows, GPU models, and advanced causal inference are later capabilities.
4. Provider credentials are optional for public endpoints and must be supplied through environment-based secrets when required; secrets are never committed.
5. Initial development does not imply HIPAA, GDPR, or DPDP Act compliance. Applicability and obligations require qualified legal and security review before deployment with regulated or personal data.

## Change control

Update requirement IDs and the traceability matrix when scope changes. Each implementation phase should record what was delivered, validation performed, unresolved risks, and deviations from this baseline. A passing software test is not scientific validation.
