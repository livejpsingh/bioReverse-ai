"""Knowledge graph subgraph builder (Cytoscape.js-compatible JSON)."""

from app.modules.hair_follicle.aga import get_disease_module


def build_workspace_subgraph(
    *,
    workspace_id: str,
    workspace_name: str,
    disease_module: str,
    sources: list,
    datasets: list,
    hypotheses: list,
) -> dict:
    """Return a Cytoscape.js-compatible `{nodes, edges}` graph for a workspace."""
    nodes: list[dict] = []
    edges: list[dict] = []
    seen_nodes: set[str] = set()

    def add_node(node_id: str, label: str, node_type: str, **extra) -> None:
        if node_id in seen_nodes:
            return
        seen_nodes.add(node_id)
        nodes.append({"data": {"id": node_id, "label": label, "type": node_type, **extra}})

    root_id = f"module:{disease_module}"
    add_node(root_id, workspace_name, "disease_module")

    mod = get_disease_module(disease_module)
    if mod is not None:
        for axis in mod.signaling_axes:
            axis_id = f"axis:{axis.id}"
            add_node(axis_id, axis.name, "pathway", markers=axis.key_markers)
            edges.append({"data": {"id": f"e:{axis_id}:{root_id}", "source": axis_id, "target": root_id, "label": "IMPLICATED_IN"}})

    for src in sources[:12]:
        src_id = f"src:{src.provider_id}"
        short_label = (src.title or src.provider_id)[:42]
        add_node(
            src_id,
            short_label,
            "clinical_trial" if src.provider == "ClinicalTrials.gov" else "publication",
            provider=src.provider,
            provider_id=src.provider_id,
            url=src.source_url,
        )
        edges.append({"data": {"id": f"e:{src_id}:{root_id}", "source": src_id, "target": root_id, "label": "INFORMS"}})

    for ds in datasets[:6]:
        ds_id = f"ds:{ds.id}"
        add_node(ds_id, ds.name[:32], "dataset", sha256=ds.input_sha256[:12])
        edges.append({"data": {"id": f"e:{ds_id}:{root_id}", "source": ds_id, "target": root_id, "label": "EVALUATED_FOR"}})

    for hyp in hypotheses[:8]:
        hyp_id = f"hyp:{hyp.id}"
        add_node(hyp_id, f"Hypothesis ({hyp.review_status})", "hypothesis", statement=hyp.statement)
        edges.append({"data": {"id": f"e:{hyp_id}:{root_id}", "source": hyp_id, "target": root_id, "label": "ASSOCIATED_WITH"}})

    return {
        "workspace_id": workspace_id,
        "node_count": len(nodes),
        "edge_count": len(edges),
        "nodes": nodes,
        "edges": edges,
    }


def render_report_markdown(workspace_name: str, version: int, content: dict) -> str:
    """Render a versioned research report dict as readable Markdown."""
    lines = [
        f"# BioReverse AI Research Report — {workspace_name} (v{version})",
        "",
        "> Research prototype output only. Not medical advice, diagnosis, or clinically validated evidence.",
        "",
        f"## Research Question",
        str(content.get("research_question", "Unavailable")),
        "",
        "## Executive Summary",
        str(content.get("executive_summary", "Unavailable")),
        "",
        "## Data Sources",
    ]
    sources = content.get("data_sources") or []
    if isinstance(sources, list) and sources:
        for src in sources:
            lines.append(
                f"- **{src.get('provider')}** `{src.get('provider_id')}` "
                f"({src.get('publication_year') or 'n.d.'}) — {src.get('source_url')}"
            )
    else:
        lines.append("No sources recorded.")

    lines.extend(["", "## Statistical Findings"])
    findings_groups = content.get("statistical_findings") or []
    if findings_groups:
        for group in findings_groups:
            for item in group:
                lines.append(
                    f"- `{item.get('feature')}`: mean diff = {item.get('mean_difference'):.3f}, "
                    f"95% CI [{item.get('ci_95_low'):.3f}, {item.get('ci_95_high'):.3f}], "
                    f"p = {item.get('p_value'):.3g}, BH q = {item.get('q_value_bh'):.3g}"
                )
    else:
        lines.append("No statistical findings recorded.")

    lines.extend(["", "## Research Hypotheses"])
    hyps = content.get("research_hypotheses") or []
    if hyps:
        for h in hyps:
            lines.append(f"- **[{h.get('status')} | {h.get('review_status')}]** {h.get('statement')}")
    else:
        lines.append("No hypotheses drafted.")

    lines.extend(["", "## Limitations"])
    for lim in content.get("limitations") or []:
        lines.append(f"- {lim}")

    lines.extend([
        "",
        "## Safety & Review Notice",
        str(content.get("safety_considerations", "")),
        "",
    ])
    return "\n".join(lines)
