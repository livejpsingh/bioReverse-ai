"""Unit tests for Phase 4 Evidence Scoring Engine, 12-step workflow, and AGA module."""

from app.engines.evidence_score import score_hypothesis_evidence
from app.engines.reverse_eng import evaluate_workflow_progress
from app.modules.hair_follicle.aga import get_disease_module, list_disease_modules


def test_evidence_scoring_caps_synthetic_data_at_low_strength():
    score = score_hypothesis_evidence(
        hypothesis_id="hyp-1",
        sample_count=8,
        q_value_bh=0.0001,
        mean_difference=1.5,
        source_count=5,
        is_synthetic=True,
        human_reviewed=True,
    )
    assert score.composite_strength_band == "low"
    assert score.composite_strength_score <= 0.34
    assert score.model_confidence > score.composite_strength_score
    assert "synthetic" in score.explanation_md.lower()


def test_evidence_scoring_separates_strength_and_confidence_for_real_data():
    score = score_hypothesis_evidence(
        hypothesis_id="hyp-2",
        sample_count=40,
        q_value_bh=0.005,
        mean_difference=1.2,
        source_count=6,
        clinical_trial_count=2,
        is_synthetic=False,
        human_reviewed=True,
    )
    assert score.composite_strength_band in {"moderate", "high"}
    assert 0.0 <= score.model_confidence <= 1.0


def test_hair_follicle_aga_module_has_12_steps_and_axes():
    modules = list_disease_modules()
    assert len(modules) == 1
    aga = get_disease_module("hair_follicle_aga")
    assert aga is not None
    assert len(aga.workflow_steps) == 12
    assert len(aga.anatomical_comparisons) >= 2
    assert len(aga.signaling_axes) >= 4


def test_workflow_progress_evaluation():
    progress = evaluate_workflow_progress(
        workspace_id="ws-1",
        disease_module="hair_follicle_aga",
        has_research_question=True,
        source_providers={"Europe PMC", "PubMed", "Reactome"},
        dataset_count=1,
        analysis_run_count=1,
        hypothesis_count=1,
        has_review_decision=True,
        report_count=1,
        agent_run_count=1,
    )
    assert progress.completed_steps == 12
    assert progress.total_steps == 12
