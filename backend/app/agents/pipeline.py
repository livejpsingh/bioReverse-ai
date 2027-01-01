"""Deterministic 10-agent state machine orchestrator."""

from datetime import UTC, datetime

from app.agents.llm_adapter import BaseLLMAdapter, DeterministicLocalAdapter
from app.agents.nodes import (
    bioinformatics_node,
    evidence_review_node,
    evidence_validation_node,
    hypothesis_generation_node,
    knowledge_graph_node,
    report_generation_node,
    research_retrieval_node,
    safety_compliance_node,
    scientific_critic_node,
    statistical_analysis_node,
)
from app.agents.state import AgentPipelineState, PipelineRunResponse

PIPELINE_NODES = [
    research_retrieval_node,
    evidence_validation_node,
    bioinformatics_node,
    statistical_analysis_node,
    knowledge_graph_node,
    hypothesis_generation_node,
    evidence_review_node,
    scientific_critic_node,
    safety_compliance_node,
    report_generation_node,
]


def run_agent_pipeline(
    state: AgentPipelineState,
    adapter: BaseLLMAdapter | None = None,
) -> PipelineRunResponse:
    """Execute the deterministic 10-agent workflow and return a validated summary."""
    active_adapter = adapter or DeterministicLocalAdapter()
    state.model_name = active_adapter.model_name

    for node_fn in PIPELINE_NODES:
        node_fn(state, active_adapter)

    completed_at = datetime.now(UTC)
    if not state.safety_passed:
        overall_status = "blocked_by_safety"
    elif any(step.status == "warning" for step in state.trace):
        overall_status = "completed_with_warnings"
    else:
        overall_status = "completed"

    return PipelineRunResponse(
        workspace_id=state.workspace_id,
        model_name=state.model_name,
        overall_status=overall_status,
        started_at=state.started_at,
        completed_at=completed_at,
        agent_count=len(state.trace),
        verified_citation_count=len(state.verified_sources),
        dropped_source_count=state.dropped_source_count,
        kg_triple_count=len(state.kg_triples),
        safety_passed=state.safety_passed,
        critic_findings=state.critic_findings,
        safety_findings=state.safety_findings,
        kg_triples=state.kg_triples,
        compiled_report_summary=state.compiled_report_summary,
        trace=state.trace,
    )
