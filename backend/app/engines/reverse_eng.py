"""12-Step Reverse-Engineering Workflow Engine."""

from typing import Literal

from pydantic import BaseModel


class WorkflowStepDefinition(BaseModel):
    step: int
    title: str
    description: str


class WorkflowStepStatus(BaseModel):
    step: int
    title: str
    description: str
    status: Literal["completed", "in_progress", "pending"]


class WorkspaceWorkflowResponse(BaseModel):
    workspace_id: str
    disease_module: str
    completed_steps: int
    total_steps: int = 12
    steps: list[WorkflowStepStatus]


DEFAULT_12_STEPS: list[WorkflowStepDefinition] = [
    WorkflowStepDefinition(step=1, title="Define Healthy Reference State", description="Specify control tissue, cell type, or baseline comparator."),
    WorkflowStepDefinition(step=2, title="Characterize Disease State", description="Document target phenotype and anatomical paradox comparisons."),
    WorkflowStepDefinition(step=3, title="Ingest Literature & Provenance", description="Retrieve source-linked records from Europe PMC / PubMed."),
    WorkflowStepDefinition(step=4, title="Discover Public Omics & Trials", description="Query NCBI GEO, Ensembl, UniProt, Reactome, and ClinicalTrials.gov."),
    WorkflowStepDefinition(step=5, title="Import & Validate Dataset", description="Verify sample integrity, feature consistency, and SHA-256 hash."),
    WorkflowStepDefinition(step=6, title="Differential Analysis", description="Run Welch's t-test with Benjamini-Hochberg FDR correction."),
    WorkflowStepDefinition(step=7, title="Pathway & Mechanism Mapping", description="Link significant features to curated Reactome/biology axes."),
    WorkflowStepDefinition(step=8, title="Knowledge Graph Grounding", description="Anchor typed entity-relation triples to verified accessions."),
    WorkflowStepDefinition(step=9, title="Draft Competing Hypotheses", description="Generate association-tagged, falsifiable research statements."),
    WorkflowStepDefinition(step=10, title="Evidence Scoring & Critique", description="Separate evidence strength from model confidence and flag confounders."),
    WorkflowStepDefinition(step=11, title="Safety & Human Review Gate", description="Block unsafe claims and record qualified reviewer decisions."),
    WorkflowStepDefinition(step=12, title="Versioned Research Report", description="Export reproducible JSON report with full provenance trail."),
]


def evaluate_workflow_progress(
    *,
    workspace_id: str,
    disease_module: str,
    has_research_question: bool,
    source_providers: set[str],
    dataset_count: int,
    analysis_run_count: int,
    hypothesis_count: int,
    has_review_decision: bool,
    report_count: int,
    agent_run_count: int = 0,
    steps_override: list[WorkflowStepDefinition] | None = None,
) -> WorkspaceWorkflowResponse:
    defs = steps_override or DEFAULT_12_STEPS
    has_literature = bool(source_providers & {"Europe PMC", "PubMed"})
    has_multi_db = bool(source_providers & {"NCBI GEO", "Ensembl", "UniProt", "Reactome", "ClinicalTrials.gov"})
    completion_map = {
        1: has_research_question,
        2: has_research_question,
        3: has_literature,
        4: has_multi_db,
        5: dataset_count > 0,
        6: analysis_run_count > 0,
        7: has_multi_db or agent_run_count > 0,
        8: agent_run_count > 0,
        9: hypothesis_count > 0,
        10: agent_run_count > 0 and hypothesis_count > 0,
        11: has_review_decision,
        12: report_count > 0,
    }
    statuses: list[WorkflowStepStatus] = []
    completed = 0
    for item in defs:
        is_done = completion_map.get(item.step, False)
        if is_done:
            completed += 1
        statuses.append(
            WorkflowStepStatus(
                step=item.step,
                title=item.title,
                description=item.description,
                status="completed" if is_done else "pending",
            )
        )
    return WorkspaceWorkflowResponse(
        workspace_id=workspace_id,
        disease_module=disease_module,
        completed_steps=completed,
        total_steps=len(defs),
        steps=statuses,
    )
