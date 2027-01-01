"""FastAPI entry point for the BioReverse AI MVP foundation."""

import os
import hashlib
import json
import time
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, select, text

from datetime import UTC, datetime

from app.agents.pipeline import run_agent_pipeline
from app.agents.state import AgentPipelineState, PipelineRunResponse
from app.analysis import DifferentialRequest, DifferentialResponse, run_differential_analysis
from app.audit import AuditLogView, list_audit_events, record_audit_event
from app.config import settings
from app.connectors.base import ConnectorInfo, ConnectorSearchResponse
from app.connectors.europe_pmc import LiteratureSearchResponse, search_literature
from app.connectors.registry import list_connectors, run_connector_search
from app.db import get_db
from app.datasets import DatasetCreate, DatasetView, quality_summary
from app.api.v1.modules import router as modules_router
from app.engines.evidence_score import EvidenceScoreBreakdown, score_hypothesis_evidence
from app.engines.graph_and_report import build_workspace_subgraph, render_report_markdown
from app.engines.reverse_eng import WorkspaceWorkflowResponse, evaluate_workflow_progress
from app.models import AnalysisRun, AuditLog, DatasetAsset, Hypothesis, ResearchReport, ReviewDecision
from app.modules.hair_follicle.aga import get_disease_module
from app.research import AnalysisRunView, HypothesisView, ReportView, ReviewRequest, ReviewView
from app.workspaces import (
    LOCAL_ORGANIZATION_ID,
    SourceView,
    WorkspaceCreate,
    WorkspaceView,
    create_workspace,
    get_workspace,
    list_workspaces,
    save_search_records,
    workspace_sources,
)


def dataset_view(dataset: DatasetAsset) -> DatasetView:
    quality = dataset.quality_json
    return DatasetView(
        id=dataset.id,
        workspace_id=dataset.workspace_id,
        name=dataset.name,
        format_version=dataset.format_version,
        input_sha256=dataset.input_sha256,
        sample_count=quality["sample_count"],
        feature_count=quality["feature_count"],
        groups=quality["groups"],
        quality=quality,
        created_at=dataset.created_at,
    )

app = FastAPI(
    title="BioReverse AI Research API",
    version="0.1.0",
    description=(
        "Research-support API. Outputs are not medical advice, diagnoses, prescriptions, "
        "or clinically validated outcomes."
    ),
)
allowed_origins = [origin.strip() for origin in os.getenv("BIOREVERSE_CORS_ORIGINS", "http://localhost:3000").split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(modules_router)

_START_TIME = time.monotonic()
_REQUEST_COUNT = 0
_ERROR_COUNT = 0


@app.middleware("http")
async def security_and_metrics_middleware(request: Request, call_next):
    global _REQUEST_COUNT, _ERROR_COUNT
    request_id = request.headers.get("X-Request-ID") or str(uuid4())
    _REQUEST_COUNT += 1
    response = await call_next(request)
    if response.status_code >= 500:
        _ERROR_COUNT += 1
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.get("/metrics", response_class=PlainTextResponse, tags=["operations"])
def prometheus_metrics(db: Session = Depends(get_db)):
    uptime = max(0.0, time.monotonic() - _START_TIME)
    audit_events_count = db.scalar(select(func.count()).select_from(AuditLog)) or 0
    lines = [
        "# HELP bioreverse_http_requests_total Total HTTP requests handled.",
        "# TYPE bioreverse_http_requests_total counter",
        f"bioreverse_http_requests_total {_REQUEST_COUNT}",
        "# HELP bioreverse_http_errors_total Total HTTP 5xx responses.",
        "# TYPE bioreverse_http_errors_total counter",
        f"bioreverse_http_errors_total {_ERROR_COUNT}",
        "# HELP bioreverse_audit_events_total Total immutable audit log entries.",
        "# TYPE bioreverse_audit_events_total gauge",
        f"bioreverse_audit_events_total {audit_events_count}",
        "# HELP bioreverse_uptime_seconds Process uptime in seconds.",
        "# TYPE bioreverse_uptime_seconds gauge",
        f"bioreverse_uptime_seconds {uptime:.2f}",
        "",
    ]
    return "\n".join(lines)


@app.get("/health", tags=["operations"])
async def health():
    return {"status": "ok", "service": "bioreverse-ai-api"}


@app.get("/api/v1/infra/status", tags=["operations"])
async def infra_status(db: Session = Depends(get_db)):
    pgvector_available = False
    dialect = db.bind.dialect.name if db.bind is not None else "unknown"
    if dialect == "postgresql":
        row = db.execute(text("SELECT COUNT(*) FROM pg_available_extensions WHERE name = 'vector'")).scalar()
        pgvector_available = bool(row)
    return {
        "database_dialect": dialect,
        "pgvector_configured": dialect == "postgresql",
        "pgvector_extensions_table_readable": pgvector_available,
        "redis_configured": bool(settings.redis_url),
        "neo4j_configured": bool(settings.neo4j_uri),
        "s3_configured": bool(settings.s3_endpoint_url),
        "s3_bucket": settings.s3_bucket,
        "audit_logs_enabled": True,
    }


@app.get("/api/v1/audit-logs", response_model=list[AuditLogView], tags=["governance"])
def audit_logs_list(
    resource_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return list_audit_events(
        db,
        organization_id=LOCAL_ORGANIZATION_ID,
        resource_id=resource_id,
        limit=limit,
    )


@app.get("/api/v1/connectors", response_model=list[ConnectorInfo], tags=["connectors"])
def connectors_list():
    return list_connectors()


@app.get(
    "/api/v1/connectors/{provider}/search",
    response_model=ConnectorSearchResponse,
    tags=["connectors"],
)
async def connector_search(
    provider: str,
    q: str = Query(min_length=2, max_length=300),
    page_size: int = Query(default=5, ge=1, le=50),
):
    try:
        return await run_connector_search(provider, q, page_size)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post(
    "/api/v1/workspaces/{workspace_id}/connectors/{provider}/search",
    response_model=ConnectorSearchResponse,
    tags=["connectors"],
)
async def workspace_connector_search(
    workspace_id: str,
    provider: str,
    q: str = Query(min_length=2, max_length=300),
    page_size: int = Query(default=5, ge=1, le=50),
    db: Session = Depends(get_db),
):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    try:
        result = await run_connector_search(provider, q, page_size)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    save_search_records(db, workspace, f"[{provider}] {q}", result.records)
    record_audit_event(
        db,
        organization_id=workspace.organization_id,
        action="connector.searched",
        resource_type="workspace",
        resource_id=workspace.id,
        details={"provider": provider, "query": q, "returned_count": result.returned_count},
    )
    return result


@app.get("/api/v1/literature/search", response_model=LiteratureSearchResponse, tags=["literature"])
async def literature_search(
    q: str = Query(min_length=2, max_length=300),
    page_size: int = Query(default=10, ge=1, le=100),
):
    try:
        return await search_literature(q, page_size)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/v1/workspaces", response_model=WorkspaceView, status_code=201, tags=["workspaces"])
def workspace_create(request: WorkspaceCreate, db: Session = Depends(get_db)):
    workspace = create_workspace(db, request)
    record_audit_event(
        db,
        organization_id=workspace.organization_id,
        action="workspace.created",
        resource_type="workspace",
        resource_id=workspace.id,
        details={"name": workspace.name, "disease_module": workspace.disease_module},
    )
    return workspace


@app.get("/api/v1/workspaces", response_model=list[WorkspaceView], tags=["workspaces"])
def workspaces_list(db: Session = Depends(get_db)):
    return list_workspaces(db)


@app.get("/api/v1/workspaces/{workspace_id}", response_model=WorkspaceView, tags=["workspaces"])
def workspace_get(workspace_id: str, db: Session = Depends(get_db)):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return workspace


@app.post(
    "/api/v1/workspaces/{workspace_id}/literature/search",
    response_model=LiteratureSearchResponse,
    tags=["literature"],
)
async def workspace_literature_search(
    workspace_id: str,
    q: str = Query(min_length=2, max_length=300),
    page_size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    try:
        result = await search_literature(q, page_size)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    save_search_records(db, workspace, q, result.records)
    record_audit_event(
        db,
        organization_id=workspace.organization_id,
        action="literature.searched",
        resource_type="workspace",
        resource_id=workspace.id,
        details={"query": q, "returned_count": result.returned_count},
    )
    return result


@app.get(
    "/api/v1/workspaces/{workspace_id}/sources",
    response_model=list[SourceView],
    tags=["literature"],
)
def workspace_sources_list(workspace_id: str, db: Session = Depends(get_db)):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return workspace_sources(db, workspace)


@app.post(
    "/api/v1/workspaces/{workspace_id}/datasets",
    response_model=DatasetView,
    status_code=201,
    tags=["datasets"],
)
def import_dataset(workspace_id: str, request: DatasetCreate, db: Session = Depends(get_db)):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    samples = [sample.model_dump() for sample in request.samples]
    canonical = json.dumps(samples, sort_keys=True, separators=(",", ":"), allow_nan=False)
    dataset = DatasetAsset(
        workspace_id=workspace.id,
        name=request.name,
        input_sha256=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        samples_json=samples,
        quality_json=quality_summary(samples),
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)
    record_audit_event(
        db,
        organization_id=workspace.organization_id,
        action="dataset.imported",
        resource_type="workspace",
        resource_id=workspace.id,
        details={"dataset_id": dataset.id, "input_sha256": dataset.input_sha256, "name": dataset.name},
    )
    return dataset_view(dataset)


@app.get(
    "/api/v1/workspaces/{workspace_id}/datasets",
    response_model=list[DatasetView],
    tags=["datasets"],
)
def list_datasets(workspace_id: str, db: Session = Depends(get_db)):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    datasets = db.scalars(
        select(DatasetAsset).where(DatasetAsset.workspace_id == workspace.id).order_by(DatasetAsset.created_at.desc())
    )
    return [dataset_view(item) for item in datasets]


@app.post(
    "/api/v1/workspaces/{workspace_id}/datasets/{dataset_id}/analysis/differential",
    response_model=AnalysisRunView,
    status_code=201,
    tags=["analysis"],
)
def analyze_dataset(workspace_id: str, dataset_id: str, db: Session = Depends(get_db)):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    dataset = db.scalar(
        select(DatasetAsset).where(DatasetAsset.id == dataset_id, DatasetAsset.workspace_id == workspace.id)
    )
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    reference_name, comparison_name = "reference", "comparison"
    reference = {feature: [] for feature in dataset.samples_json[0]["features"]}
    comparison = {feature: [] for feature in reference}
    for sample in dataset.samples_json:
        target = reference if sample["group"] == reference_name else comparison
        for feature, value in sample["features"].items():
            target[feature].append(value)
    request = DifferentialRequest(reference=reference, comparison=comparison)
    result = run_differential_analysis(request)
    manifest = {
        "dataset_id": dataset.id,
        "dataset_sha256": dataset.input_sha256,
        "reference_group": reference_name,
        "comparison_group": comparison_name,
        "analysis_request": request.model_dump(),
    }
    run = AnalysisRun(
        workspace_id=workspace.id,
        method=result.method,
        method_version="0.1.0",
        input_sha256=dataset.input_sha256,
        input_json=manifest,
        result_json=result.model_dump(mode="json"),
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    record_audit_event(
        db,
        organization_id=workspace.organization_id,
        action="analysis.executed",
        resource_type="workspace",
        resource_id=workspace.id,
        details={"analysis_run_id": run.id, "dataset_id": dataset.id, "method": run.method},
    )
    return AnalysisRunView(
        id=run.id, workspace_id=run.workspace_id, method=run.method,
        method_version=run.method_version, input_sha256=run.input_sha256,
        result=run.result_json, created_at=run.created_at,
    )


@app.get(
    "/api/v1/workspaces/{workspace_id}/analysis-runs",
    response_model=list[AnalysisRunView],
    tags=["analysis"],
)
def list_analysis_runs(workspace_id: str, db: Session = Depends(get_db)):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    runs = db.scalars(
        select(AnalysisRun)
        .where(AnalysisRun.workspace_id == workspace.id)
        .order_by(AnalysisRun.created_at.desc())
    )
    return [
        AnalysisRunView(
            id=run.id,
            workspace_id=run.workspace_id,
            method=run.method,
            method_version=run.method_version,
            input_sha256=run.input_sha256,
            result=run.result_json,
            created_at=run.created_at,
        )
        for run in runs
    ]


@app.get(
    "/api/v1/workspaces/{workspace_id}/hypotheses",
    response_model=list[HypothesisView],
    tags=["hypotheses"],
)
def list_hypotheses(workspace_id: str, db: Session = Depends(get_db)):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return list(
        db.scalars(
            select(Hypothesis)
            .where(Hypothesis.workspace_id == workspace.id)
            .order_by(Hypothesis.created_at.desc())
        )
    )


@app.post(
    "/api/v1/analysis/differential",
    response_model=DifferentialResponse,
    tags=["analysis"],
)
async def differential_analysis(request: DifferentialRequest):
    try:
        return run_differential_analysis(request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post(
    "/api/v1/workspaces/{workspace_id}/analysis/differential",
    response_model=AnalysisRunView,
    status_code=201,
    tags=["analysis"],
)
def workspace_differential_analysis(
    workspace_id: str,
    request: DifferentialRequest,
    db: Session = Depends(get_db),
):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    try:
        result = run_differential_analysis(request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    input_payload = request.model_dump()
    input_hash = hashlib.sha256(
        json.dumps(input_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    run = AnalysisRun(
        workspace_id=workspace.id,
        method=result.method,
        method_version="0.1.0",
        input_sha256=input_hash,
        input_json=input_payload,
        result_json=result.model_dump(mode="json"),
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return AnalysisRunView(
        id=run.id,
        workspace_id=run.workspace_id,
        method=run.method,
        method_version=run.method_version,
        input_sha256=run.input_sha256,
        result=run.result_json,
        created_at=run.created_at,
    )


@app.post(
    "/api/v1/workspaces/{workspace_id}/hypotheses/from-analysis/{analysis_run_id}",
    response_model=list[HypothesisView],
    status_code=201,
    tags=["hypotheses"],
)
def hypotheses_from_analysis(
    workspace_id: str,
    analysis_run_id: str,
    db: Session = Depends(get_db),
):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    run = db.scalar(
        select(AnalysisRun).where(AnalysisRun.id == analysis_run_id, AnalysisRun.workspace_id == workspace.id)
    )
    if run is None:
        raise HTTPException(status_code=404, detail="Analysis run not found")
    already_drafted = list(
        db.scalars(select(Hypothesis).where(Hypothesis.analysis_run_id == run.id))
    )
    if already_drafted:
        return already_drafted
    candidates = []
    for item in run.result_json.get("results", []):
        if item.get("q_value_bh", 1.0) <= 0.05:
            direction = "higher" if item.get("mean_difference", 0.0) > 0 else "lower"
            statement = (
                f"In this dataset, feature {item['feature']} is {direction} in the comparison group "
                "than in the reference group. This association should be tested in an independent "
                "dataset and does not establish a biological mechanism or causal effect."
            )
            candidates.append(
                Hypothesis(
                    workspace_id=workspace.id,
                    analysis_run_id=run.id,
                    statement=statement,
                    evidence_status="computational_association",
                    review_status="pending_human_review",
                )
            )
    db.add_all(candidates)
    db.commit()
    for candidate in candidates:
        db.refresh(candidate)
    return candidates


@app.post(
    "/api/v1/hypotheses/{hypothesis_id}/review",
    response_model=ReviewView,
    status_code=201,
    tags=["review"],
)
def review_hypothesis(hypothesis_id: str, request: ReviewRequest, db: Session = Depends(get_db)):
    hypothesis = db.get(Hypothesis, hypothesis_id)
    if hypothesis is None:
        raise HTTPException(status_code=404, detail="Hypothesis not found")
    if get_workspace(db, hypothesis.workspace_id) is None:
        raise HTTPException(status_code=404, detail="Hypothesis not found")
    decision = ReviewDecision(
        hypothesis_id=hypothesis.id,
        reviewer_name=request.reviewer_name,
        decision=request.decision,
        rationale=request.rationale,
    )
    hypothesis.review_status = request.decision
    db.add(decision)
    db.commit()
    db.refresh(decision)
    record_audit_event(
        db,
        organization_id=LOCAL_ORGANIZATION_ID,
        action="hypothesis.reviewed",
        resource_type="workspace",
        resource_id=hypothesis.workspace_id,
        actor_id=decision.reviewer_name,
        details={"hypothesis_id": hypothesis.id, "decision": decision.decision},
    )
    return ReviewView(
        hypothesis_id=hypothesis.id,
        review_status=hypothesis.review_status,
        reviewer_name=decision.reviewer_name,
        decision=decision.decision,
        rationale=decision.rationale,
        created_at=decision.created_at,
    )


@app.post(
    "/api/v1/workspaces/{workspace_id}/reports",
    response_model=ReportView,
    status_code=201,
    tags=["reports"],
)
def create_research_report(workspace_id: str, db: Session = Depends(get_db)):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    sources = workspace_sources(db, workspace)
    runs = list(db.scalars(select(AnalysisRun).where(AnalysisRun.workspace_id == workspace.id)))
    hypotheses = list(db.scalars(select(Hypothesis).where(Hypothesis.workspace_id == workspace.id)))
    reviews = list(
        db.scalars(
            select(ReviewDecision)
            .join(Hypothesis, ReviewDecision.hypothesis_id == Hypothesis.id)
            .where(Hypothesis.workspace_id == workspace.id)
            .order_by(ReviewDecision.created_at.asc())
        )
    )
    content = {
        "research_question": workspace.research_question,
        "executive_summary": "Research prototype report. Findings are exploratory and not clinically validated.",
        "scientific_background": "Not supplied in this MVP; review cited records before adding background claims.",
        "data_sources": [
            {"provider": item.provider, "provider_id": item.provider_id, "source_url": item.source_url,
             "doi": item.doi, "publication_year": item.publication_year, "journal": item.journal,
             "retrieved_at": item.retrieved_at.isoformat()}
            for item in sources
        ],
        "dataset_quality_assessment": [
            {"dataset_id": item.id, "name": item.name, "sha256": item.input_sha256,
             "quality": item.quality_json}
            for item in db.scalars(select(DatasetAsset).where(DatasetAsset.workspace_id == workspace.id))
        ] or "No imported dataset is available.",
        "analysis_methodology": [run.method for run in runs],
        "statistical_findings": [run.result_json.get("results", []) for run in runs],
        "biological_mechanism_interpretation": "Not inferred. Statistical association does not identify a mechanism.",
        "supporting_evidence": "Source records are listed as retrieved literature; no claim-level evidence review is implemented yet.",
        "contradictory_evidence": "Not assessed in this MVP.",
        "research_hypotheses": [
            {"id": item.id, "statement": item.statement, "status": item.evidence_status,
             "review_status": item.review_status, "analysis_run_id": item.analysis_run_id}
            for item in hypotheses
        ],
        "human_review_history": [
            {"hypothesis_id": item.hypothesis_id, "reviewer_name": item.reviewer_name,
             "decision": item.decision, "rationale": item.rationale, "created_at": item.created_at.isoformat()}
            for item in reviews
        ] or "No human review decisions recorded.",
        "potential_research_prospects": "Independently replicate computational associations and evaluate tissue/cell context before mechanistic interpretation.",
        "uncertainty_assessment": "Reported intervals and adjusted p-values describe the supplied sample data under the selected test; they are not evidence-strength scores or probabilities of clinical success.",
        "safety_considerations": "Research support only. No diagnosis, prescription, treatment recommendation, or personal experimentation guidance.",
        "limitations": ["Dataset import is JSON sample-table only; file upload and biological metadata are unavailable", "No claim-level citation entailment review", "No causal inference", "No AI-generated mechanism hypotheses", "Prototype reviewer identity is self-reported and not authenticated"],
        "required_independent_validation": "Independent dataset replication and qualified scientific review are required.",
        "references": [{"provider_id": item.provider_id, "source_url": item.source_url, "doi": item.doi} for item in sources],
        "reproducibility_information": [
            {"analysis_run_id": run.id, "method_version": run.method_version, "input_sha256": run.input_sha256,
             "dataset_id": run.input_json.get("dataset_id")}
            for run in runs
        ],
        "review_status": "Hypotheses require human review; approval here means approval for a research report only, not clinical actionability.",
    }
    latest = db.scalar(
        select(func.max(ResearchReport.version)).where(ResearchReport.workspace_id == workspace.id)
    ) or 0
    report = ResearchReport(workspace_id=workspace.id, version=latest + 1, content=content)
    db.add(report)
    db.commit()
    db.refresh(report)
    record_audit_event(
        db,
        organization_id=workspace.organization_id,
        action="report.generated",
        resource_type="workspace",
        resource_id=workspace.id,
        details={"report_id": report.id, "version": report.version},
    )
    return ReportView(id=report.id, workspace_id=report.workspace_id, version=report.version,
                      content=report.content, created_at=report.created_at)


@app.get(
    "/api/v1/workspaces/{workspace_id}/reports",
    response_model=list[ReportView],
    tags=["reports"],
)
def list_research_reports(workspace_id: str, db: Session = Depends(get_db)):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    reports = db.scalars(
        select(ResearchReport).where(ResearchReport.workspace_id == workspace.id).order_by(ResearchReport.version.desc())
    )
    return [ReportView(id=item.id, workspace_id=item.workspace_id, version=item.version,
                       content=item.content, created_at=item.created_at) for item in reports]


@app.post(
    "/api/v1/workspaces/{workspace_id}/agents/run",
    response_model=PipelineRunResponse,
    tags=["agents"],
)
def run_workspace_agents(workspace_id: str, db: Session = Depends(get_db)):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    sources = workspace_sources(db, workspace)
    datasets = list(db.scalars(select(DatasetAsset).where(DatasetAsset.workspace_id == workspace.id)))
    runs = list(db.scalars(select(AnalysisRun).where(AnalysisRun.workspace_id == workspace.id)))
    hypotheses = list(db.scalars(select(Hypothesis).where(Hypothesis.workspace_id == workspace.id)))

    state = AgentPipelineState(
        workspace_id=workspace.id,
        workspace_name=workspace.name,
        disease_module=workspace.disease_module,
        research_question=workspace.research_question,
        model_name="deterministic-local-v1",
        started_at=datetime.now(UTC),
        raw_sources=[
            {
                "provider": item.provider,
                "provider_id": item.provider_id,
                "source_url": item.source_url,
                "doi": item.doi,
                "title": item.title,
            }
            for item in sources
        ],
        raw_datasets=[
            {
                "id": item.id,
                "name": item.name,
                "input_sha256": item.input_sha256,
                "quality_json": item.quality_json,
            }
            for item in datasets
        ],
        raw_analysis_runs=[
            {
                "id": item.id,
                "method": item.method,
                "result_json": item.result_json,
            }
            for item in runs
        ],
        raw_hypotheses=[
            {
                "id": item.id,
                "analysis_run_id": item.analysis_run_id,
                "statement": item.statement,
                "evidence_status": item.evidence_status,
                "review_status": item.review_status,
            }
            for item in hypotheses
        ],
    )
    result = run_agent_pipeline(state)
    record_audit_event(
        db,
        organization_id=workspace.organization_id,
        action="agents.pipeline_run",
        resource_type="workspace",
        resource_id=workspace.id,
        details={
            "overall_status": result.overall_status,
            "agent_count": result.agent_count,
            "verified_citations": result.verified_citation_count,
            "kg_triples": result.kg_triple_count,
            "safety_passed": result.safety_passed,
        },
    )
    return result


@app.get(
    "/api/v1/workspaces/{workspace_id}/workflow",
    response_model=WorkspaceWorkflowResponse,
    tags=["workflow"],
)
def workspace_workflow_status(workspace_id: str, db: Session = Depends(get_db)):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    sources = workspace_sources(db, workspace)
    dataset_count = db.scalar(
        select(func.count()).select_from(DatasetAsset).where(DatasetAsset.workspace_id == workspace.id)
    ) or 0
    analysis_count = db.scalar(
        select(func.count()).select_from(AnalysisRun).where(AnalysisRun.workspace_id == workspace.id)
    ) or 0
    hypothesis_count = db.scalar(
        select(func.count()).select_from(Hypothesis).where(Hypothesis.workspace_id == workspace.id)
    ) or 0
    review_count = db.scalar(
        select(func.count())
        .select_from(ReviewDecision)
        .join(Hypothesis, ReviewDecision.hypothesis_id == Hypothesis.id)
        .where(Hypothesis.workspace_id == workspace.id)
    ) or 0
    report_count = db.scalar(
        select(func.count()).select_from(ResearchReport).where(ResearchReport.workspace_id == workspace.id)
    ) or 0
    agent_run_count = db.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.resource_id == workspace.id, AuditLog.action == "agents.pipeline_run")
    ) or 0
    module = get_disease_module(workspace.disease_module)
    return evaluate_workflow_progress(
        workspace_id=workspace.id,
        disease_module=workspace.disease_module,
        has_research_question=bool(workspace.research_question),
        source_providers={item.provider for item in sources},
        dataset_count=dataset_count,
        analysis_run_count=analysis_count,
        hypothesis_count=hypothesis_count,
        has_review_decision=review_count > 0,
        report_count=report_count,
        agent_run_count=agent_run_count,
        steps_override=module.workflow_steps if module else None,
    )


@app.get(
    "/api/v1/workspaces/{workspace_id}/hypotheses/{hypothesis_id}/evidence",
    response_model=EvidenceScoreBreakdown,
    tags=["evidence"],
)
def hypothesis_evidence_score(workspace_id: str, hypothesis_id: str, db: Session = Depends(get_db)):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    hypothesis = db.scalar(
        select(Hypothesis).where(Hypothesis.id == hypothesis_id, Hypothesis.workspace_id == workspace.id)
    )
    if hypothesis is None:
        raise HTTPException(status_code=404, detail="Hypothesis not found")
    sources = workspace_sources(db, workspace)
    run = db.get(AnalysisRun, hypothesis.analysis_run_id)
    dataset = None
    if run is not None:
        ds_id = run.input_json.get("dataset_id")
        if ds_id:
            dataset = db.get(DatasetAsset, ds_id)
    sample_count = int(dataset.quality_json.get("sample_count", 0)) if dataset else 0
    is_synthetic = bool(dataset and "synthetic" in dataset.name.lower())
    q_val = None
    mean_diff = None
    if run is not None and run.result_json.get("results"):
        first = run.result_json["results"][0]
        q_val = first.get("q_value_bh")
        mean_diff = first.get("mean_difference")
    clinical_trial_count = sum(1 for s in sources if s.provider == "ClinicalTrials.gov")
    return score_hypothesis_evidence(
        hypothesis_id=hypothesis.id,
        sample_count=sample_count,
        q_value_bh=q_val,
        mean_difference=mean_diff,
        source_count=len(sources),
        clinical_trial_count=clinical_trial_count,
        is_synthetic=is_synthetic,
        human_reviewed=hypothesis.review_status != "pending_human_review",
    )


@app.get(
    "/api/v1/workspaces/{workspace_id}/graph/subgraph",
    tags=["graph"],
)
def workspace_graph_subgraph(workspace_id: str, db: Session = Depends(get_db)):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    sources = workspace_sources(db, workspace)
    datasets = list(db.scalars(select(DatasetAsset).where(DatasetAsset.workspace_id == workspace.id)))
    hypotheses = list(db.scalars(select(Hypothesis).where(Hypothesis.workspace_id == workspace.id)))
    return build_workspace_subgraph(
        workspace_id=workspace.id,
        workspace_name=workspace.name,
        disease_module=workspace.disease_module,
        sources=sources,
        datasets=datasets,
        hypotheses=hypotheses,
    )


@app.get(
    "/api/v1/workspaces/{workspace_id}/reports/{version}/markdown",
    response_class=PlainTextResponse,
    tags=["reports"],
)
def export_report_markdown(workspace_id: str, version: int, db: Session = Depends(get_db)):
    workspace = get_workspace(db, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    report = db.scalar(
        select(ResearchReport).where(
            ResearchReport.workspace_id == workspace.id,
            ResearchReport.version == version,
        )
    )
    if report is None:
        raise HTTPException(status_code=404, detail="Report version not found")
    return render_report_markdown(workspace.name, report.version, report.content)
