"""Pydantic v2 state and output contracts for the 10-agent research pipeline."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class AgentTraceStep(BaseModel):
    step_order: int
    agent_name: str
    status: Literal["completed", "warning", "blocked"]
    summary: str
    duration_ms: int = 0
    outputs: dict[str, Any] = Field(default_factory=dict)


class VerifiedSourceRef(BaseModel):
    provider: str
    provider_id: str
    source_url: str
    doi: str | None = None
    verified: bool
    verification_note: str


class KGTriple(BaseModel):
    subject: str
    subject_label: str
    predicate: str
    object: str
    object_label: str
    anchor_id: str


class CriticFinding(BaseModel):
    severity: Literal["info", "warning", "high"]
    category: str
    message: str


class SafetyFinding(BaseModel):
    severity: Literal["info", "warning", "critical"]
    rule: str
    message: str


class AgentPipelineState(BaseModel):
    workspace_id: str
    workspace_name: str
    disease_module: str
    research_question: str
    model_name: str
    started_at: datetime

    # Inputs loaded from persistent storage
    raw_sources: list[dict[str, Any]] = Field(default_factory=list)
    raw_datasets: list[dict[str, Any]] = Field(default_factory=list)
    raw_analysis_runs: list[dict[str, Any]] = Field(default_factory=list)
    raw_hypotheses: list[dict[str, Any]] = Field(default_factory=list)

    # Agent outputs
    verified_sources: list[VerifiedSourceRef] = Field(default_factory=list)
    dropped_source_count: int = 0
    dataset_summary: dict[str, Any] = Field(default_factory=dict)
    statistical_summary: dict[str, Any] = Field(default_factory=dict)
    kg_triples: list[KGTriple] = Field(default_factory=list)
    hypothesis_summaries: list[dict[str, Any]] = Field(default_factory=list)
    clinical_evidence_summary: dict[str, Any] = Field(default_factory=dict)
    critic_findings: list[CriticFinding] = Field(default_factory=list)
    safety_findings: list[SafetyFinding] = Field(default_factory=list)
    safety_passed: bool = True
    compiled_report_summary: dict[str, Any] = Field(default_factory=dict)

    trace: list[AgentTraceStep] = Field(default_factory=list)


class PipelineRunResponse(BaseModel):
    workspace_id: str
    model_name: str
    overall_status: Literal["completed", "completed_with_warnings", "blocked_by_safety"]
    started_at: datetime
    completed_at: datetime
    agent_count: int
    verified_citation_count: int
    dropped_source_count: int
    kg_triple_count: int
    safety_passed: bool
    critic_findings: list[CriticFinding]
    safety_findings: list[SafetyFinding]
    kg_triples: list[KGTriple]
    compiled_report_summary: dict[str, Any]
    trace: list[AgentTraceStep]
