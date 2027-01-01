"""Unit tests for the Phase 3 deterministic 10-agent pipeline."""

from datetime import UTC, datetime

from app.agents.pipeline import run_agent_pipeline
from app.agents.state import AgentPipelineState


def test_ten_agent_pipeline_executes_and_validates_citations():
    state = AgentPipelineState(
        workspace_id="ws-1",
        workspace_name="AGA test",
        disease_module="hair_follicle_aga",
        research_question="How do frontal and occipital dermal papilla cells differ?",
        model_name="deterministic-local-v1",
        started_at=datetime.now(UTC),
        raw_sources=[
            {
                "provider": "PubMed",
                "provider_id": "PMID:12345",
                "source_url": "https://pubmed.ncbi.nlm.nih.gov/12345/",
                "doi": "10.1000/valid",
                "title": "Valid paper",
            },
            {
                "provider": "Unknown",
                "provider_id": "",
                "source_url": "not-a-url",
                "doi": None,
                "title": "Invalid record",
            },
        ],
        raw_datasets=[
            {
                "id": "ds-1",
                "name": "Synthetic demo",
                "input_sha256": "a" * 64,
                "quality_json": {"sample_count": 8, "feature_count": 1, "status": "passed"},
            }
        ],
        raw_analysis_runs=[
            {
                "id": "run-1",
                "method": "welch_t_test_bh",
                "result_json": {"results": [{"feature": "AR", "q_value_bh": 0.001}]},
            }
        ],
        raw_hypotheses=[
            {
                "id": "hyp-1",
                "analysis_run_id": "run-1",
                "statement": "Feature AR is higher in comparison group. This does not establish causation.",
                "evidence_status": "computational_association",
                "review_status": "pending_human_review",
            }
        ],
    )
    result = run_agent_pipeline(state)
    assert result.agent_count == 10
    assert result.verified_citation_count == 1
    assert result.dropped_source_count == 1
    assert result.kg_triple_count == 3
    assert result.safety_passed is True
    assert result.overall_status == "completed_with_warnings"
    categories = {f.category for f in result.critic_findings}
    assert {"sample_size", "synthetic_data", "correlation_vs_causation", "human_review"} <= categories


def test_safety_agent_blocks_prohibited_dosage_language():
    state = AgentPipelineState(
        workspace_id="ws-2",
        workspace_name="Unsafe test",
        disease_module="hair_follicle_aga",
        research_question="Should I prescribe 5 mg daily for this patient?",
        model_name="deterministic-local-v1",
        started_at=datetime.now(UTC),
    )
    result = run_agent_pipeline(state)
    assert result.safety_passed is False
    assert result.overall_status == "blocked_by_safety"
    rules = {f.rule for f in result.safety_findings}
    assert "no_prescription" in rules
    assert "no_dosage" in rules
