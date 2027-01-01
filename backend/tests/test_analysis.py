from app.analysis import DifferentialRequest, run_differential_analysis


def test_analysis_reports_effect_interval_and_adjusted_p_value():
    request = DifferentialRequest(
        reference={"gene_a": [1.0, 1.1, 0.9, 1.0], "gene_b": [4.0, 4.1, 3.9, 4.0]},
        comparison={"gene_a": [2.0, 2.1, 1.9, 2.0], "gene_b": [4.0, 4.1, 3.9, 4.0]},
    )
    response = run_differential_analysis(request)
    gene_a, gene_b = response.results
    assert gene_a.feature == "gene_a"
    assert gene_a.mean_difference == 1.0
    assert gene_a.ci_95_low < gene_a.mean_difference < gene_a.ci_95_high
    assert 0 <= gene_a.p_value <= gene_a.q_value_bh <= 1
    assert gene_b.mean_difference == 0
    assert gene_b.p_value == 1


def test_analysis_requires_same_features_and_two_observations():
    try:
        DifferentialRequest(reference={"x": [1]}, comparison={"y": [1, 2]})
    except ValueError:
        pass
    else:
        raise AssertionError("invalid feature groups must be rejected")


def test_analysis_rejects_zero_within_group_variance():
    request = DifferentialRequest(
        reference={"constant": [1.0, 1.0]},
        comparison={"constant": [2.0, 2.0]},
    )
    try:
        run_differential_analysis(request)
    except ValueError as error:
        assert "no within-group variation" in str(error)
    else:
        raise AssertionError("undefined inferential tests must be rejected")


def test_analysis_computes_effect_sizes_and_nonparametric_check():
    request = DifferentialRequest(
        reference={"AR": [1.0, 1.1, 0.9, 1.0]},
        comparison={"AR": [2.0, 2.1, 1.9, 2.0]},
    )
    res = run_differential_analysis(request).results[0]
    assert res.log2_fold_change is not None
    assert abs(res.log2_fold_change - 1.0) < 1e-6
    assert res.cohens_d is not None and res.cohens_d > 5.0
    assert res.hedges_g is not None and res.hedges_g < res.cohens_d
    assert res.mann_whitney_u_p_value is not None
    assert 0.0 <= res.mann_whitney_u_p_value <= 0.05


def test_analysis_leaves_log2fc_none_for_non_positive_means():
    request = DifferentialRequest(
        reference={"delta": [-1.0, -0.5, -1.5]},
        comparison={"delta": [1.0, 0.5, 1.5]},
    )
    res = run_differential_analysis(request).results[0]
    assert res.log2_fold_change is None
