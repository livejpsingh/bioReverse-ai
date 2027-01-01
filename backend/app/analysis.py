"""Transparent exploratory statistical methods for BioReverse AI."""

from math import isfinite, log2

import numpy as np
from pydantic import BaseModel, Field, model_validator
from scipy import stats


class DifferentialRequest(BaseModel):
    reference: dict[str, list[float]] = Field(min_length=1)
    comparison: dict[str, list[float]] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_features_and_values(self):
        if set(self.reference) != set(self.comparison):
            raise ValueError("reference and comparison must contain identical feature names")
        if not self.reference:
            raise ValueError("at least one feature is required")
        for group_name, group in (("reference", self.reference), ("comparison", self.comparison)):
            for feature, values in group.items():
                if len(values) < 2:
                    raise ValueError(f"{group_name}.{feature} requires at least two observations")
                if not all(isfinite(value) for value in values):
                    raise ValueError(f"{group_name}.{feature} contains a non-finite value")
        return self


class FeatureResult(BaseModel):
    feature: str
    reference_n: int
    comparison_n: int
    reference_mean: float
    comparison_mean: float
    mean_difference: float
    log2_fold_change: float | None = None
    cohens_d: float | None = None
    hedges_g: float | None = None
    ci_95_low: float
    ci_95_high: float
    welch_t: float
    p_value: float
    q_value_bh: float
    mann_whitney_u_p_value: float | None = None


class DifferentialResponse(BaseModel):
    method: str = (
        "Welch two-sample t-test; Benjamini-Hochberg FDR; "
        "Cohen's d / Hedges' g / log2FC; Mann-Whitney U sensitivity check"
    )
    interpretation: str = (
        "Exploratory computational findings only; statistical results do not establish "
        "biological causation or clinical relevance."
    )
    results: list[FeatureResult]


def _benjamini_hochberg(p_values: list[float]) -> list[float]:
    count = len(p_values)
    order = sorted(range(count), key=p_values.__getitem__)
    adjusted = [1.0] * count
    running_min = 1.0
    for rank_index in range(count - 1, -1, -1):
        original_index = order[rank_index]
        rank = rank_index + 1
        running_min = min(running_min, p_values[original_index] * count / rank)
        adjusted[original_index] = min(1.0, running_min)
    return adjusted


def _effect_sizes(reference: np.ndarray, comparison: np.ndarray) -> tuple[float | None, float | None, float | None]:
    ref_mean = float(reference.mean())
    cmp_mean = float(comparison.mean())
    log2_fc = float(log2(cmp_mean / ref_mean)) if ref_mean > 0 and cmp_mean > 0 else None

    n1, n2 = len(reference), len(comparison)
    df = n1 + n2 - 2
    if df <= 0:
        return log2_fc, None, None
    pooled_var = ((n1 - 1) * float(reference.var(ddof=1)) + (n2 - 1) * float(comparison.var(ddof=1))) / df
    if pooled_var <= 0:
        return log2_fc, None, None
    cohens_d = float((cmp_mean - ref_mean) / np.sqrt(pooled_var))
    # Small-sample bias correction (Hedges' g)
    correction = 1.0 - (3.0 / (4.0 * df - 1.0)) if (4 * df - 1) > 0 else 1.0
    hedges_g = float(cohens_d * correction)
    return log2_fc, cohens_d, hedges_g


def run_differential_analysis(request: DifferentialRequest) -> DifferentialResponse:
    pending = []
    for feature in sorted(request.reference):
        reference = np.asarray(request.reference[feature], dtype=float)
        comparison = np.asarray(request.comparison[feature], dtype=float)
        test = stats.ttest_ind(comparison, reference, equal_var=False)
        difference = float(comparison.mean() - reference.mean())
        ref_var = float(reference.var(ddof=1))
        cmp_var = float(comparison.var(ddof=1))
        standard_error = float(np.sqrt(ref_var / len(reference) + cmp_var / len(comparison)))
        if standard_error == 0:
            raise ValueError(f"{feature} has no within-group variation; inferential testing is undefined")
        numerator = (ref_var / len(reference) + cmp_var / len(comparison)) ** 2
        denominator = (ref_var / len(reference)) ** 2 / (len(reference) - 1) + (
            (cmp_var / len(comparison)) ** 2 / (len(comparison) - 1)
        )
        degrees_freedom = numerator / denominator if denominator else float("inf")
        critical = float(stats.t.ppf(0.975, degrees_freedom))
        log2_fc, cohens_d, hedges_g = _effect_sizes(reference, comparison)
        mw_res = stats.mannwhitneyu(comparison, reference, alternative="two-sided")
        pending.append(
            {
                "feature": feature,
                "reference_n": len(reference),
                "comparison_n": len(comparison),
                "reference_mean": float(reference.mean()),
                "comparison_mean": float(comparison.mean()),
                "mean_difference": difference,
                "log2_fold_change": log2_fc,
                "cohens_d": cohens_d,
                "hedges_g": hedges_g,
                "ci_95_low": difference - critical * standard_error,
                "ci_95_high": difference + critical * standard_error,
                "welch_t": float(test.statistic),
                "p_value": float(test.pvalue),
                "mann_whitney_u_p_value": float(mw_res.pvalue),
            }
        )
    q_values = _benjamini_hochberg([item["p_value"] for item in pending])
    results = [FeatureResult(**item, q_value_bh=q_value) for item, q_value in zip(pending, q_values)]
    return DifferentialResponse(results=results)
