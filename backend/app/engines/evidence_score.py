"""Transparent multi-factor Evidence Scoring Engine.

Explicitly separates *scientific evidence strength* from *model confidence*.
All scores are heuristic research-support indicators, not clinical probabilities.
"""

from typing import Literal

from pydantic import BaseModel, Field


class EvidenceScoreBreakdown(BaseModel):
    hypothesis_id: str
    scoring_version: str = "1.0.0"
    study_quality: float = Field(ge=0.0, le=1.0)
    sample_size_score: float = Field(ge=0.0, le=1.0)
    stat_significance_score: float = Field(ge=0.0, le=1.0)
    effect_size_score: float = Field(ge=0.0, le=1.0)
    replication_score: float = Field(ge=0.0, le=1.0)
    bio_relevance: float = Field(ge=0.0, le=1.0)
    clinical_relevance: float = Field(ge=0.0, le=1.0)
    confounding_penalty: float = Field(ge=0.0, le=1.0)
    contradiction_penalty: float = Field(ge=0.0, le=1.0)
    publication_bias_risk: float = Field(ge=0.0, le=1.0)
    safety_uncertainty: float = Field(ge=0.0, le=1.0)
    composite_strength_score: float = Field(ge=0.0, le=1.0)
    composite_strength_band: Literal["low", "moderate", "high"]
    model_confidence: float = Field(ge=0.0, le=1.0)
    is_synthetic_data: bool
    explanation_md: str


def score_hypothesis_evidence(
    *,
    hypothesis_id: str,
    sample_count: int,
    q_value_bh: float | None,
    mean_difference: float | None,
    source_count: int,
    clinical_trial_count: int = 0,
    is_synthetic: bool = False,
    human_reviewed: bool = False,
) -> EvidenceScoreBreakdown:
    """Compute a transparent heuristic evidence score with separate model confidence."""
    study_quality = 0.15 if is_synthetic else (0.55 if source_count >= 3 else 0.35)
    sample_size_score = min(1.0, sample_count / 60.0) if sample_count > 0 else 0.0

    if q_value_bh is None:
        stat_significance_score = 0.0
    elif q_value_bh <= 0.001:
        stat_significance_score = 0.9
    elif q_value_bh <= 0.01:
        stat_significance_score = 0.75
    elif q_value_bh <= 0.05:
        stat_significance_score = 0.55
    else:
        stat_significance_score = 0.15

    if mean_difference is None:
        effect_size_score = 0.0
    else:
        effect_size_score = min(1.0, abs(mean_difference) / 2.0)

    # Single-dataset MVP runs have not been independently replicated yet.
    replication_score = 0.1 if not is_synthetic else 0.0
    bio_relevance = 0.25 if is_synthetic else min(0.85, 0.3 + 0.08 * source_count)
    clinical_relevance = min(0.8, 0.2 * clinical_trial_count) if not is_synthetic else 0.0

    confounding_penalty = 0.25 if sample_count < 16 else 0.1
    contradiction_penalty = 0.1  # Not yet systematically audited against opposing literature.
    publication_bias_risk = 0.2
    safety_uncertainty = 0.35 if not human_reviewed else 0.15

    positive = (
        0.20 * study_quality
        + 0.15 * sample_size_score
        + 0.15 * stat_significance_score
        + 0.10 * effect_size_score
        + 0.15 * replication_score
        + 0.15 * bio_relevance
        + 0.10 * clinical_relevance
    )
    penalties = 0.35 * confounding_penalty + 0.25 * contradiction_penalty + 0.15 * safety_uncertainty
    raw_strength = max(0.0, min(1.0, positive - penalties))

    # Synthetic demonstration data is strictly capped in the "low" strength band.
    if is_synthetic:
        raw_strength = min(raw_strength, 0.34)

    if raw_strength >= 0.70:
        band: Literal["low", "moderate", "high"] = "high"
    elif raw_strength >= 0.40:
        band = "moderate"
    else:
        band = "low"

    # Model confidence reflects deterministic computation completeness, NOT scientific truth.
    model_confidence = round(
        min(
            0.95,
            0.35
            + (0.20 if q_value_bh is not None else 0.0)
            + (0.15 if sample_count >= 4 else 0.0)
            + (0.15 if source_count > 0 else 0.0)
            + (0.10 if human_reviewed else 0.0),
        ),
        3,
    )

    explanation = (
        f"**Evidence strength:** `{band}` ({raw_strength:.2f}/1.00) · "
        f"**Model confidence (data completeness):** {model_confidence:.2f}/1.00. "
        + (
            "Dataset is labeled synthetic, so evidence strength is capped at `low`. "
            if is_synthetic
            else "Single-dataset analysis lacks independent replication; interpret as exploratory. "
        )
        + "Evidence strength and model confidence are intentionally separate and do not establish clinical efficacy."
    )

    return EvidenceScoreBreakdown(
        hypothesis_id=hypothesis_id,
        study_quality=round(study_quality, 3),
        sample_size_score=round(sample_size_score, 3),
        stat_significance_score=round(stat_significance_score, 3),
        effect_size_score=round(effect_size_score, 3),
        replication_score=round(replication_score, 3),
        bio_relevance=round(bio_relevance, 3),
        clinical_relevance=round(clinical_relevance, 3),
        confounding_penalty=round(confounding_penalty, 3),
        contradiction_penalty=round(contradiction_penalty, 3),
        publication_bias_risk=round(publication_bias_risk, 3),
        safety_uncertainty=round(safety_uncertainty, 3),
        composite_strength_score=round(raw_strength, 3),
        composite_strength_band=band,
        model_confidence=model_confidence,
        is_synthetic_data=is_synthetic,
        explanation_md=explanation,
    )
