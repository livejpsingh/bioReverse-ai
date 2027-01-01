"""Ten specialized deterministic-first agent nodes for BioReverse AI."""

import re
import time

from app.agents.llm_adapter import BaseLLMAdapter
from app.agents.state import (
    AgentPipelineState,
    AgentTraceStep,
    CriticFinding,
    KGTriple,
    SafetyFinding,
    VerifiedSourceRef,
)

PROHIBITED_ADVICE_PATTERNS = [
    (re.compile(r"\bprescrib(e|ed|ing)\b", re.IGNORECASE), "no_prescription", "Prescription language detected."),
    (re.compile(r"\b\d+\s*(mg|mcg|iu)\s*(daily|twice daily|per day)\b", re.IGNORECASE), "no_dosage", "Specific dosage instruction detected."),
    (re.compile(r"\bdiagnos(e|is)\s+(your|this patient)\b", re.IGNORECASE), "no_diagnosis", "Clinical diagnosis claim detected."),
]


def _record_step(
    state: AgentPipelineState,
    *,
    order: int,
    name: str,
    status: str,
    summary: str,
    start: float,
    outputs: dict | None = None,
) -> None:
    duration_ms = int((time.perf_counter() - start) * 1000)
    state.trace.append(
        AgentTraceStep(
            step_order=order,
            agent_name=name,
            status=status,
            summary=summary,
            duration_ms=duration_ms,
            outputs=outputs or {},
        )
    )


def research_retrieval_node(state: AgentPipelineState, adapter: BaseLLMAdapter) -> None:
    start = time.perf_counter()
    count = len(state.raw_sources)
    providers = sorted({str(item.get("provider", "unknown")) for item in state.raw_sources})
    summary = adapter.summarize_grounded(
        task="research_retrieval",
        facts={"sources_loaded": count, "providers": providers},
    )
    _record_step(
        state,
        order=1,
        name="Research Retrieval Agent",
        status="completed" if count > 0 else "warning",
        summary=summary,
        start=start,
        outputs={"source_count": count, "providers": providers},
    )


def evidence_validation_node(state: AgentPipelineState, adapter: BaseLLMAdapter) -> None:
    start = time.perf_counter()
    verified: list[VerifiedSourceRef] = []
    dropped = 0
    for item in state.raw_sources:
        provider_id = str(item.get("provider_id") or "").strip()
        source_url = str(item.get("source_url") or "").strip()
        provider = str(item.get("provider") or "unknown").strip()
        doi = item.get("doi")
        if provider_id and source_url.startswith(("http://", "https://")):
            note = "Verified accession and URL present" + ("; DOI recorded" if doi else "; DOI unavailable")
            verified.append(
                VerifiedSourceRef(
                    provider=provider,
                    provider_id=provider_id,
                    source_url=source_url,
                    doi=doi,
                    verified=True,
                    verification_note=note,
                )
            )
        else:
            dropped += 1
    state.verified_sources = verified
    state.dropped_source_count = dropped
    summary = adapter.summarize_grounded(
        task="evidence_validation",
        facts={"verified": len(verified), "dropped": dropped},
    )
    _record_step(
        state,
        order=2,
        name="Evidence Validation Agent",
        status="warning" if dropped > 0 else "completed",
        summary=summary,
        start=start,
        outputs={"verified_count": len(verified), "dropped_count": dropped},
    )


def bioinformatics_node(state: AgentPipelineState, adapter: BaseLLMAdapter) -> None:
    start = time.perf_counter()
    dataset_count = len(state.raw_datasets)
    total_samples = sum(int(d.get("quality_json", {}).get("sample_count", 0)) for d in state.raw_datasets)
    passed_qc = sum(1 for d in state.raw_datasets if d.get("quality_json", {}).get("status", "passed") == "passed")
    state.dataset_summary = {
        "dataset_count": dataset_count,
        "total_samples": total_samples,
        "passed_qc": passed_qc,
    }
    summary = adapter.summarize_grounded(task="bioinformatics", facts=state.dataset_summary)
    _record_step(
        state,
        order=3,
        name="Bioinformatics Agent",
        status="completed" if dataset_count > 0 else "warning",
        summary=summary,
        start=start,
        outputs=state.dataset_summary,
    )


def statistical_analysis_node(state: AgentPipelineState, adapter: BaseLLMAdapter) -> None:
    start = time.perf_counter()
    run_count = len(state.raw_analysis_runs)
    significant_features = 0
    methods: set[str] = set()
    for run in state.raw_analysis_runs:
        methods.add(str(run.get("method", "unknown")))
        for item in run.get("result_json", {}).get("results", []):
            if float(item.get("q_value_bh", 1.0)) <= 0.05:
                significant_features += 1
    state.statistical_summary = {
        "analysis_run_count": run_count,
        "significant_features_fdr_05": significant_features,
        "methods": sorted(methods),
    }
    summary = adapter.summarize_grounded(task="statistical_analysis", facts=state.statistical_summary)
    _record_step(
        state,
        order=4,
        name="Statistical Analysis Agent",
        status="completed" if run_count > 0 else "warning",
        summary=summary,
        start=start,
        outputs=state.statistical_summary,
    )


def knowledge_graph_node(state: AgentPipelineState, adapter: BaseLLMAdapter) -> None:
    start = time.perf_counter()
    triples: list[KGTriple] = []
    for src in state.verified_sources[:20]:
        triples.append(
            KGTriple(
                subject=src.provider_id,
                subject_label="Publication" if src.provider in {"Europe PMC", "PubMed"} else "ScientificRecord",
                predicate="INFORMS",
                object=state.disease_module,
                object_label="DiseaseModule",
                anchor_id=src.provider_id,
            )
        )
    for ds in state.raw_datasets[:10]:
        ds_id = str(ds.get("id", "dataset"))
        triples.append(
            KGTriple(
                subject=str(ds.get("name", "dataset")),
                subject_label="Dataset",
                predicate="EVALUATED_FOR",
                object=state.disease_module,
                object_label="DiseaseModule",
                anchor_id=ds_id,
            )
        )
    for hyp in state.raw_hypotheses[:10]:
        triples.append(
            KGTriple(
                subject=str(hyp.get("id", "hypothesis")),
                subject_label="Hypothesis",
                predicate="ASSOCIATED_WITH",
                object=state.disease_module,
                object_label="DiseaseModule",
                anchor_id=str(hyp.get("analysis_run_id", hyp.get("id", ""))),
            )
        )
    state.kg_triples = triples
    summary = adapter.summarize_grounded(
        task="knowledge_graph",
        facts={"triples_extracted": len(triples), "neo4j_persisted": False},
    )
    _record_step(
        state,
        order=5,
        name="Knowledge Graph Agent",
        status="completed",
        summary=summary,
        start=start,
        outputs={"triple_count": len(triples)},
    )


def hypothesis_generation_node(state: AgentPipelineState, adapter: BaseLLMAdapter) -> None:
    start = time.perf_counter()
    summaries = [
        {
            "id": hyp.get("id"),
            "evidence_status": hyp.get("evidence_status", "computational_association"),
            "review_status": hyp.get("review_status", "pending_human_review"),
            "statement": hyp.get("statement", ""),
        }
        for hyp in state.raw_hypotheses
    ]
    state.hypothesis_summaries = summaries
    summary = adapter.summarize_grounded(
        task="hypothesis_generation",
        facts={"hypotheses": len(summaries)},
    )
    _record_step(
        state,
        order=6,
        name="Hypothesis Generation Agent",
        status="completed" if summaries else "warning",
        summary=summary,
        start=start,
        outputs={"hypothesis_count": len(summaries)},
    )


def evidence_review_node(state: AgentPipelineState, adapter: BaseLLMAdapter) -> None:
    start = time.perf_counter()
    clinical_trials = [s for s in state.verified_sources if s.provider == "ClinicalTrials.gov"]
    omics_datasets = [s for s in state.verified_sources if s.provider in {"NCBI GEO", "Ensembl", "UniProt", "Reactome"}]
    literature = [s for s in state.verified_sources if s.provider in {"Europe PMC", "PubMed"}]
    state.clinical_evidence_summary = {
        "clinical_trial_records": len(clinical_trials),
        "omics_and_pathway_records": len(omics_datasets),
        "literature_records": len(literature),
    }
    summary = adapter.summarize_grounded(
        task="evidence_review",
        facts=state.clinical_evidence_summary,
    )
    _record_step(
        state,
        order=7,
        name="Evidence Review Agent",
        status="completed",
        summary=summary,
        start=start,
        outputs=state.clinical_evidence_summary,
    )


def scientific_critic_node(state: AgentPipelineState, adapter: BaseLLMAdapter) -> None:
    start = time.perf_counter()
    findings: list[CriticFinding] = []
    if not state.verified_sources:
        findings.append(
            CriticFinding(
                severity="warning",
                category="evidence_gap",
                message="No verified external citations are attached to this workspace.",
            )
        )
    for ds in state.raw_datasets:
        n = int(ds.get("quality_json", {}).get("sample_count", 0))
        if n < 10:
            findings.append(
                CriticFinding(
                    severity="warning",
                    category="sample_size",
                    message=f"Dataset '{ds.get('name')}' has small sample size (n={n}); statistical power may be limited.",
                )
            )
        if "synthetic" in str(ds.get("name", "")).lower():
            findings.append(
                CriticFinding(
                    severity="info",
                    category="synthetic_data",
                    message=f"Dataset '{ds.get('name')}' is labeled synthetic; findings cannot be generalized to biology.",
                )
            )
    if state.raw_hypotheses:
        findings.append(
            CriticFinding(
                severity="info",
                category="correlation_vs_causation",
                message="All drafted hypotheses represent computational associations only; causal inference requires independent perturbation evidence.",
            )
        )
    if any(h.get("review_status") == "pending_human_review" for h in state.raw_hypotheses):
        findings.append(
            CriticFinding(
                severity="warning",
                category="human_review",
                message="One or more hypotheses are still pending human scientific review.",
            )
        )
    state.critic_findings = findings
    has_warning = any(f.severity in {"warning", "high"} for f in findings)
    summary = adapter.summarize_grounded(
        task="scientific_critic",
        facts={"findings": len(findings), "warnings": sum(1 for f in findings if f.severity != "info")},
    )
    _record_step(
        state,
        order=8,
        name="Scientific Critic Agent",
        status="warning" if has_warning else "completed",
        summary=summary,
        start=start,
        outputs={"finding_count": len(findings)},
    )


def safety_compliance_node(state: AgentPipelineState, adapter: BaseLLMAdapter) -> None:
    start = time.perf_counter()
    findings: list[SafetyFinding] = []
    texts_to_check = [state.research_question] + [str(h.get("statement", "")) for h in state.raw_hypotheses]
    blocked = False
    for text in texts_to_check:
        for pattern, rule, message in PROHIBITED_ADVICE_PATTERNS:
            if pattern.search(text):
                findings.append(SafetyFinding(severity="critical", rule=rule, message=message))
                blocked = True
    if not blocked:
        findings.append(
            SafetyFinding(
                severity="info",
                rule="research_only_gate",
                message="No prescription, dosage, or diagnosis instructions detected. Research-only disclaimer enforced.",
            )
        )
    state.safety_findings = findings
    state.safety_passed = not blocked
    summary = adapter.summarize_grounded(
        task="safety_compliance",
        facts={"safety_passed": state.safety_passed, "findings": len(findings)},
    )
    _record_step(
        state,
        order=9,
        name="Safety & Compliance Agent",
        status="completed" if state.safety_passed else "blocked",
        summary=summary,
        start=start,
        outputs={"safety_passed": state.safety_passed, "finding_count": len(findings)},
    )


def report_generation_node(state: AgentPipelineState, adapter: BaseLLMAdapter) -> None:
    start = time.perf_counter()
    state.compiled_report_summary = {
        "workspace_name": state.workspace_name,
        "disease_module": state.disease_module,
        "verified_citations": len(state.verified_sources),
        "datasets": state.dataset_summary.get("dataset_count", 0),
        "analysis_runs": state.statistical_summary.get("analysis_run_count", 0),
        "hypotheses": len(state.hypothesis_summaries),
        "kg_triples": len(state.kg_triples),
        "critic_findings": len(state.critic_findings),
        "safety_passed": state.safety_passed,
        "disclaimer": "Exploratory research support only. Not clinically validated or medical advice.",
    }
    summary = adapter.summarize_grounded(
        task="report_generation",
        facts={"compiled": True, "safety_passed": state.safety_passed},
    )
    _record_step(
        state,
        order=10,
        name="Report Generation Agent",
        status="completed" if state.safety_passed else "blocked",
        summary=summary,
        start=start,
        outputs=state.compiled_report_summary,
    )
