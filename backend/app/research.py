"""Research workflow contracts and transparent MVP hypothesis drafting."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class AnalysisRunView(BaseModel):
    id: str
    workspace_id: str
    method: str
    method_version: str
    input_sha256: str
    result: dict
    created_at: datetime


class HypothesisView(BaseModel):
    id: str
    workspace_id: str
    analysis_run_id: str
    statement: str
    evidence_status: str
    review_status: str
    created_at: datetime


class ReviewRequest(BaseModel):
    reviewer_name: str = Field(min_length=2, max_length=200)
    decision: Literal["approve_for_research_report", "reject", "revision_requested"]
    rationale: str = Field(min_length=8, max_length=4000)


class ReviewView(BaseModel):
    hypothesis_id: str
    review_status: str
    reviewer_name: str
    decision: str
    rationale: str
    created_at: datetime


class ReportView(BaseModel):
    id: str
    workspace_id: str
    version: int
    content: dict
    created_at: datetime
