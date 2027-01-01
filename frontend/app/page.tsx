"use client";

import { FormEvent, useEffect, useState } from "react";

type RecordItem = { provider?: string; provider_id: string; title: string | null; summary?: string | null; author_string: string | null; journal: string | null; publication_year: number | null; source_url: string; doi: string | null };
type ConnectorOption = { id: string; label: string; category: string; description: string };
type SearchResponse = { provider_label?: string; hit_count: number; returned_count: number; records: RecordItem[] };
type WorkspaceResponse = { id: string; name: string; research_question: string; disease_module?: string };
type AnalysisResult = { feature: string; mean_difference: number; ci_95_low: number; ci_95_high: number; p_value: number; q_value_bh: number };
type AnalysisRun = { id: string; method: string; input_sha256: string; result: { results?: AnalysisResult[] }; created_at: string };
type Hypothesis = { id: string; statement: string; evidence_status: string; review_status: string };
type Report = { id: string; version: number; content: Record<string, unknown> };
type DatasetResponse = { id: string; input_sha256: string; quality: { sample_count: number; feature_count: number; status?: string } };
type AuditLogItem = { id: string; action: string; actor_id: string; payload_hash: string; created_at: string };
type AgentTraceStep = { step_order: number; agent_name: string; status: string; summary: string; duration_ms: number };
type CriticFinding = { severity: string; category: string; message: string };
type SafetyFinding = { severity: string; rule: string; message: string };
type PipelineRunResult = {
  overall_status: string;
  agent_count: number;
  verified_citation_count: number;
  dropped_source_count: number;
  kg_triple_count: number;
  safety_passed: boolean;
  critic_findings: CriticFinding[];
  safety_findings: SafetyFinding[];
  trace: AgentTraceStep[];
};
type EvidenceScore = {
  hypothesis_id: string;
  composite_strength_score: number;
  composite_strength_band: string;
  model_confidence: number;
  study_quality: number;
  sample_size_score: number;
  stat_significance_score: number;
  replication_score: number;
  confounding_penalty: number;
  is_synthetic_data: boolean;
};
type WorkflowStep = { step: number; title: string; status: string };
type WorkflowStatus = { completed_steps: number; total_steps: number; steps: WorkflowStep[] };
type SignalingAxis = { id: string; name: string; key_markers: string[]; direction_note: string };
type DiseaseModule = { id: string; name: string; description: string; signaling_axes: SignalingAxis[]; recommended_queries: string[] };
type GraphNode = { data: { id: string; label: string; type: string; provider_id?: string; url?: string; statement?: string } };
type GraphEdge = { data: { id: string; source: string; target: string; label: string } };
type GraphSubgraph = { node_count: number; edge_count: number; nodes: GraphNode[]; edges: GraphEdge[] };

const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
const DEFAULT_CONNECTORS: ConnectorOption[] = [
  { id: "europe_pmc", label: "Europe PMC", category: "literature", description: "Biomedical literature" },
  { id: "pubmed", label: "PubMed", category: "literature", description: "NCBI PubMed citations" },
  { id: "ncbi_geo", label: "NCBI GEO", category: "omics", description: "Expression datasets" },
  { id: "ensembl", label: "Ensembl", category: "genomics", description: "Human gene lookup" },
  { id: "uniprot", label: "UniProt", category: "proteomics", description: "Human proteins" },
  { id: "reactome", label: "Reactome", category: "pathways", description: "Curated pathways" },
  { id: "clinical_trials", label: "ClinicalTrials.gov", category: "clinical", description: "Clinical studies" },
];

const NODE_COLORS: Record<string, string> = {
  disease_module: "#136b58",
  pathway: "#2e6f95",
  publication: "#6c5b7b",
  clinical_trial: "#b5651d",
  dataset: "#3b7a57",
  hypothesis: "#9a3b3b",
};

export default function Home() {
  const [query, setQuery] = useState("androgenetic alopecia hair follicle biology");
  const [connectors, setConnectors] = useState<ConnectorOption[]>(DEFAULT_CONNECTORS);
  const [provider, setProvider] = useState("europe_pmc");
  const [search, setSearch] = useState<SearchResponse | null>(null);
  const [searchError, setSearchError] = useState("");
  const [busy, setBusy] = useState(false);
  const [analysis, setAnalysis] = useState<AnalysisResult[] | null>(null);
  const [analysisError, setAnalysisError] = useState("");
  const [workspaceName, setWorkspaceName] = useState("Hair follicle research");
  const [researchQuestion, setResearchQuestion] = useState("Which biological findings distinguish androgen-sensitive scalp follicles from relatively resistant follicles?");
  const [workspaces, setWorkspaces] = useState<WorkspaceResponse[]>([]);
  const [workspace, setWorkspace] = useState<WorkspaceResponse | null>(null);
  const [workspaceError, setWorkspaceError] = useState("");
  const [analysisRunId, setAnalysisRunId] = useState("");
  const [datasetInfo, setDatasetInfo] = useState<DatasetResponse | null>(null);
  const [datasetText, setDatasetText] = useState(JSON.stringify({
    name: "Synthetic two-group demonstration",
    samples: [
      { sample_id: "R1", group: "reference", features: { example_feature: 1.0 } },
      { sample_id: "R2", group: "reference", features: { example_feature: 1.2 } },
      { sample_id: "R3", group: "reference", features: { example_feature: 1.1 } },
      { sample_id: "R4", group: "reference", features: { example_feature: 0.9 } },
      { sample_id: "C1", group: "comparison", features: { example_feature: 1.8 } },
      { sample_id: "C2", group: "comparison", features: { example_feature: 2.1 } },
      { sample_id: "C3", group: "comparison", features: { example_feature: 2.0 } },
      { sample_id: "C4", group: "comparison", features: { example_feature: 1.9 } },
    ],
  }, null, 2));
  const [hypotheses, setHypotheses] = useState<Hypothesis[]>([]);
  const [reviewerName, setReviewerName] = useState("");
  const [report, setReport] = useState<Report | null>(null);
  const [reportViewMode, setReportViewMode] = useState<"formatted" | "json">("formatted");
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [pipelineResult, setPipelineResult] = useState<PipelineRunResult | null>(null);
  const [pipelineBusy, setPipelineBusy] = useState(false);
  const [evidenceScores, setEvidenceScores] = useState<Record<string, EvidenceScore>>({});
  const [workflowStatus, setWorkflowStatus] = useState<WorkflowStatus | null>(null);
  const [agaModule, setAgaModule] = useState<DiseaseModule | null>(null);
  const [subgraph, setSubgraph] = useState<GraphSubgraph | null>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [workflowError, setWorkflowError] = useState("");

  async function refreshWorkspaceExtras(workspaceId: string) {
    try {
      const [auditRes, wfRes, graphRes] = await Promise.all([
        fetch(`${apiBase}/api/v1/audit-logs?resource_id=${encodeURIComponent(workspaceId)}&limit=15`),
        fetch(`${apiBase}/api/v1/workspaces/${encodeURIComponent(workspaceId)}/workflow`),
        fetch(`${apiBase}/api/v1/workspaces/${encodeURIComponent(workspaceId)}/graph/subgraph`),
      ]);
      if (auditRes.ok) setAuditLogs(await auditRes.json());
      if (wfRes.ok) setWorkflowStatus(await wfRes.json());
      if (graphRes.ok) setSubgraph(await graphRes.json());
    } catch {
      // Keep UI usable if refresh fails transiently.
    }
  }

  async function loadEvidenceScore(hypothesisId: string) {
    if (!workspace) return;
    try {
      const response = await fetch(`${apiBase}/api/v1/workspaces/${workspace.id}/hypotheses/${hypothesisId}/evidence`);
      if (!response.ok) return;
      const score: EvidenceScore = await response.json();
      setEvidenceScores(prev => ({ ...prev, [hypothesisId]: score }));
    } catch {
      // Ignore transient error.
    }
  }

  async function loadWorkspaceState(selected: WorkspaceResponse) {
    setWorkspace(selected);
    setWorkflowError("");
    setAnalysisError("");
    setSearchError("");
    setSelectedNode(null);
    try {
      const [sourcesRes, datasetsRes, runsRes, hypRes, reportsRes] = await Promise.all([
        fetch(`${apiBase}/api/v1/workspaces/${selected.id}/sources`),
        fetch(`${apiBase}/api/v1/workspaces/${selected.id}/datasets`),
        fetch(`${apiBase}/api/v1/workspaces/${selected.id}/analysis-runs`),
        fetch(`${apiBase}/api/v1/workspaces/${selected.id}/hypotheses`),
        fetch(`${apiBase}/api/v1/workspaces/${selected.id}/reports`),
      ]);
      if (sourcesRes.ok) {
        const records: RecordItem[] = await sourcesRes.json();
        setSearch(records.length ? { hit_count: records.length, returned_count: records.length, records } : null);
      } else setSearch(null);
      if (datasetsRes.ok) {
        const datasets: DatasetResponse[] = await datasetsRes.json();
        setDatasetInfo(datasets[0] ?? null);
      } else setDatasetInfo(null);
      if (runsRes.ok) {
        const runs: AnalysisRun[] = await runsRes.json();
        setAnalysisRunId(runs[0]?.id ?? "");
        setAnalysis(runs[0]?.result?.results ?? null);
      } else {
        setAnalysisRunId("");
        setAnalysis(null);
      }
      if (hypRes.ok) setHypotheses(await hypRes.json());
      else setHypotheses([]);
      if (reportsRes.ok) {
        const reports: Report[] = await reportsRes.json();
        setReport(reports[0] ?? null);
      } else setReport(null);
      await refreshWorkspaceExtras(selected.id);
    } catch {
      setWorkflowError("Failed to load saved workspace state.");
    }
  }

  useEffect(() => {
    let active = true;
    fetch(`${apiBase}/api/v1/workspaces`)
      .then(async response => {
        if (!response.ok || !active) return;
        const list: WorkspaceResponse[] = await response.json();
        if (active) setWorkspaces(list);
      })
      .catch(() => {});
    fetch(`${apiBase}/api/v1/connectors`)
      .then(async response => {
        if (!response.ok || !active) return;
        const list: ConnectorOption[] = await response.json();
        if (active && list.length > 0) setConnectors(list);
      })
      .catch(() => {});
    fetch(`${apiBase}/api/v1/modules/hair_follicle_aga`)
      .then(async response => {
        if (!response.ok || !active) return;
        const mod: DiseaseModule = await response.json();
        if (active) setAgaModule(mod);
      })
      .catch(() => {});
    return () => { active = false; };
  }, []);

  async function createWorkspace(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setWorkspaceError("");
    try {
      const response = await fetch(`${apiBase}/api/v1/workspaces`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: workspaceName, research_question: researchQuestion, disease_module: "hair_follicle_aga" }),
      });
      if (!response.ok) throw new Error(`Workspace creation failed (${response.status}).`);
      const created: WorkspaceResponse = await response.json();
      setWorkspaces(items => [created, ...items]);
      setWorkspace(created);
      setSearch(null);
      setDatasetInfo(null);
      setAnalysis(null);
      setAnalysisRunId("");
      setHypotheses([]);
      setReport(null);
      await refreshWorkspaceExtras(created.id);
    } catch (error) { setWorkspaceError(error instanceof Error ? error.message : "Workspace creation failed."); }
  }

  async function runSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setSearchError(""); setSearch(null);
    try {
      const params = new URLSearchParams({ q: query, page_size: "5" });
      const endpoint = workspace
        ? `${apiBase}/api/v1/workspaces/${workspace.id}/connectors/${provider}/search?${params}`
        : `${apiBase}/api/v1/connectors/${provider}/search?${params}`;
      const response = await fetch(endpoint, workspace ? { method: "POST" } : undefined);
      if (!response.ok) throw new Error(`Connector search failed (${response.status}).`);
      setSearch(await response.json());
      if (workspace) await refreshWorkspaceExtras(workspace.id);
    } catch (error) { setSearchError(error instanceof Error ? error.message : "Search failed."); }
    finally { setBusy(false); }
  }

  async function runExampleAnalysis() {
    setAnalysisError(""); setAnalysis(null);
    try {
      if (!workspace) throw new Error("Create or select a workspace before importing a dataset.");
      let activeDatasetId = datasetInfo?.id ?? "";
      if (!activeDatasetId) {
        let dataset: unknown;
        try { dataset = JSON.parse(datasetText); }
        catch { throw new Error("Dataset must be valid JSON."); }
        const imported = await fetch(`${apiBase}/api/v1/workspaces/${workspace.id}/datasets`, {
          method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(dataset),
        });
        if (!imported.ok) throw new Error(`Dataset import failed (${imported.status}): ${await imported.text()}`);
        const importedDataset: DatasetResponse = await imported.json();
        activeDatasetId = importedDataset.id;
        setDatasetInfo(importedDataset);
      }
      const response = await fetch(`${apiBase}/api/v1/workspaces/${workspace.id}/datasets/${activeDatasetId}/analysis/differential`, { method: "POST" });
      if (!response.ok) throw new Error(`Analysis failed (${response.status}): ${await response.text()}`);
      const result = await response.json();
      setAnalysis(result.result?.results ?? []);
      setAnalysisRunId(result.id);
      await refreshWorkspaceExtras(workspace.id);
    } catch (error) { setAnalysisError(error instanceof Error ? error.message : "Analysis failed."); }
  }

  async function draftHypotheses() {
    if (!workspace || !analysisRunId) return;
    setWorkflowError("");
    try {
      const response = await fetch(`${apiBase}/api/v1/workspaces/${workspace.id}/hypotheses/from-analysis/${analysisRunId}`, { method: "POST" });
      if (!response.ok) throw new Error(`Hypothesis drafting failed (${response.status}).`);
      setHypotheses(await response.json());
      await refreshWorkspaceExtras(workspace.id);
    } catch (error) { setWorkflowError(error instanceof Error ? error.message : "Hypothesis drafting failed."); }
  }

  async function reviewHypothesis(hypothesisId: string, decision: "approve_for_research_report" | "reject") {
    setWorkflowError("");
    try {
      const response = await fetch(`${apiBase}/api/v1/hypotheses/${hypothesisId}/review`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reviewer_name: reviewerName, decision, rationale: "Reviewed as an exploratory research finding; independent validation remains required." }),
      });
      if (!response.ok) throw new Error(`Review failed (${response.status}).`);
      const result = await response.json();
      setHypotheses(items => items.map(item => item.id === hypothesisId ? { ...item, review_status: result.review_status } : item));
      if (workspace) await refreshWorkspaceExtras(workspace.id);
    } catch (error) { setWorkflowError(error instanceof Error ? error.message : "Review failed."); }
  }

  async function generateReport() {
    if (!workspace) return;
    setWorkflowError("");
    try {
      const response = await fetch(`${apiBase}/api/v1/workspaces/${workspace.id}/reports`, { method: "POST" });
      if (!response.ok) throw new Error(`Report generation failed (${response.status}).`);
      setReport(await response.json());
      await refreshWorkspaceExtras(workspace.id);
    } catch (error) { setWorkflowError(error instanceof Error ? error.message : "Report generation failed."); }
  }

  async function runAgentPipeline() {
    if (!workspace) return;
    setPipelineBusy(true);
    setWorkflowError("");
    try {
      const response = await fetch(`${apiBase}/api/v1/workspaces/${workspace.id}/agents/run`, { method: "POST" });
      if (!response.ok) throw new Error(`Agent pipeline failed (${response.status}).`);
      setPipelineResult(await response.json());
      await refreshWorkspaceExtras(workspace.id);
    } catch (error) { setWorkflowError(error instanceof Error ? error.message : "Agent pipeline failed."); }
    finally { setPipelineBusy(false); }
  }

  function downloadJsonReport() {
    if (!report) return;
    const blob = new Blob([JSON.stringify(report.content, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `bioreverse-report-v${report.version}.json`;
    link.click();
    URL.revokeObjectURL(url);
  }

  function renderGraphSvg(graph: GraphSubgraph) {
    const cx = 320;
    const cy = 165;
    const outer = graph.nodes.slice(1);
    const radius = 122;
    const positions = new Map<string, { x: number; y: number }>();
    if (graph.nodes[0]) positions.set(graph.nodes[0].data.id, { x: cx, y: cy });
    outer.forEach((node, idx) => {
      const angle = (2 * Math.PI * idx) / Math.max(1, outer.length) - Math.PI / 2;
      positions.set(node.data.id, { x: cx + radius * Math.cos(angle), y: cy + radius * Math.sin(angle) });
    });
    return <svg viewBox="0 0 640 330" width="100%" height="310" role="img" aria-label="Workspace knowledge graph">
      {graph.edges.map(edge => {
        const s = positions.get(edge.data.source);
        const t = positions.get(edge.data.target);
        if (!s || !t) return null;
        return <line key={edge.data.id} x1={s.x} y1={s.y} x2={t.x} y2={t.y} stroke="#c3d3d2" strokeWidth={1.5} />;
      })}
      {graph.nodes.map(node => {
        const p = positions.get(node.data.id);
        if (!p) return null;
        const fill = NODE_COLORS[node.data.type] ?? "#62767d";
        const isRoot = node.data.type === "disease_module";
        return <g key={node.data.id} style={{ cursor: "pointer" }} onClick={() => setSelectedNode(node)}>
          <circle cx={p.x} cy={p.y} r={isRoot ? 22 : 12} fill={fill} opacity={selectedNode?.data.id === node.data.id ? 1 : 0.9} />
          <text x={p.x} y={p.y + (isRoot ? 36 : 24)} textAnchor="middle" fontSize="10" fill="#182b35">
            {node.data.label.length > 22 ? `${node.data.label.slice(0, 20)}…` : node.data.label}
          </text>
        </g>;
      })}
    </svg>;
  }

  return <main className="shell">
    <header className="topbar"><div className="brand">BioReverse<span> AI</span></div><div className="badge">RESEARCH PROTOTYPE</div></header>
    <section className="hero"><div className="eyebrow">Hair follicle biology · full reverse-engineering platform</div><h1>Follow the evidence<br />from question to finding.</h1><p>Explore published research across 7 official databases, inspect reproducible statistics, run the 10-agent verification workflow, and audit evidence scores. Research prototype only — not medical advice.</p></section>
    <section className="card workspace-card">
      <h2>{workspace ? workspace.name : "Start a research workspace"}</h2>
      {workspaces.length > 0 && <div className="workspace-list" aria-label="Saved workspaces">
        {workspaces.map(item => <button type="button" key={item.id} className={`chip-button${workspace?.id === item.id ? " active" : ""}`} onClick={() => loadWorkspaceState(item)}>{item.name}</button>)}
        {workspace && <button type="button" className="chip-button" onClick={() => { setWorkspace(null); setAuditLogs([]); setSearch(null); setDatasetInfo(null); setAnalysis(null); setAnalysisRunId(""); setHypotheses([]); setReport(null); setSubgraph(null); setWorkflowStatus(null); setPipelineResult(null); }}>+ New workspace</button>}
      </div>}
      {workspace ? <p className="muted">Research question: {workspace.research_question}<br />Literature searches, analyses, knowledge graph, and audit events are attached to this workspace.</p> : <form onSubmit={createWorkspace} className="workspace-form">
        <label className="field" htmlFor="workspace-name">Workspace name<input id="workspace-name" name="workspace_name" value={workspaceName} onChange={event => setWorkspaceName(event.target.value)} minLength={2} maxLength={200} required /></label>
        <label className="field" htmlFor="research-question">Research question<textarea id="research-question" name="research_question" value={researchQuestion} onChange={event => setResearchQuestion(event.target.value)} minLength={8} maxLength={2000} required /></label>
        <button className="button">Create workspace</button>
      </form>}
      {workspaceError && <p className="error" role="alert">{workspaceError}</p>}
    </section>

    {agaModule && <section className="card workspace-card">
      <h2>{agaModule.name}</h2>
      <p className="muted">{agaModule.description}</p>
      <div className="axis-grid">
        {agaModule.signaling_axes.map(axis => <div className="axis-card" key={axis.id}>
          <strong>{axis.name}</strong>
          <small>{axis.direction_note}</small>
          <div className="marker-row">{axis.key_markers.map(m => <span className="pill" key={m}>{m}</span>)}</div>
        </div>)}
      </div>
      <div className="meta-row">
        {agaModule.recommended_queries.map(q => <button type="button" key={q} className="chip-button" onClick={() => setQuery(q)}>Use query: {q}</button>)}
      </div>
    </section>}

    <section className="grid">
      <article className="card"><h2>Scientific data connectors</h2><p className="muted">Query official public databases with provenance tracking.</p>
        <form onSubmit={runSearch}>
          <label className="field" htmlFor="connector-provider">Data provider
            <select id="connector-provider" name="connector_provider" value={provider} onChange={event => setProvider(event.target.value)}>
              {connectors.map(item => <option key={item.id} value={item.id}>{item.label} ({item.category})</option>)}
            </select>
          </label>
          <label className="field" htmlFor="literature-query">Research query<input id="literature-query" name="literature_query" value={query} onChange={event => setQuery(event.target.value)} minLength={2} maxLength={300} required /></label>
          <button className="button" disabled={busy}>{busy ? "Searching…" : "Search provider"}</button>
        </form>
        {searchError && <p className="error" role="alert">{searchError}</p>}
        {search && <div className="result"><small className="muted">{search.provider_label ? `${search.provider_label} · ` : ""}{search.hit_count.toLocaleString()} records found · showing {search.returned_count}</small>{search.records.map(record => <div className="record" key={record.provider_id}><a href={record.source_url} target="_blank" rel="noreferrer">{record.title || "Untitled record"}</a>{record.summary && <small>{record.summary.length > 200 ? `${record.summary.slice(0, 200)}…` : record.summary}</small>}<small>{[record.author_string, record.journal, record.publication_year, record.doi && `DOI ${record.doi}`].filter(Boolean).join(" · ")}</small><small>{record.provider || "Europe PMC"} · {record.provider_id}</small></div>)}</div>}
      </article>
      <article className="card"><h2>Dataset and exploratory analysis</h2><p className="muted">Import a small JSON sample table, validate it, then run a reproducible two-group comparison.</p>
        <label className="field" htmlFor="dataset-json">Dataset JSON<textarea id="dataset-json" name="dataset_json" className="dataset-json" value={datasetText} onChange={event => { setDatasetText(event.target.value); setDatasetInfo(null); setAnalysisRunId(""); setAnalysis(null); setHypotheses([]); }} spellCheck={false} /></label>
        <button className="button" onClick={runExampleAnalysis} disabled={!workspace}>Import and analyze dataset</button>
        {datasetInfo && <div className="meta-row"><span className="pill">Quality: {datasetInfo.quality.status ?? "passed"}</span><span>Samples: {datasetInfo.quality.sample_count} · Features: {datasetInfo.quality.feature_count}</span><span>SHA-256: {datasetInfo.input_sha256.slice(0, 12)}…</span></div>}
        {analysisError && <p className="error" role="alert">{analysisError}</p>}
        {analysis?.map(result => {
          const maxSpan = Math.max(Math.abs(result.ci_95_low), Math.abs(result.ci_95_high), Math.abs(result.mean_difference), 1);
          const toX = (val: number) => 160 + (val / maxSpan) * 120;
          return <div className="result" key={result.feature}>
            <strong>{result.feature}</strong>
            <p>Mean difference: {result.mean_difference.toFixed(3)}<br />95% CI: [{result.ci_95_low.toFixed(3)}, {result.ci_95_high.toFixed(3)}]<br />p = {result.p_value.toPrecision(3)} · BH q = {result.q_value_bh.toPrecision(3)}</p>
            <svg viewBox="0 0 320 44" width="100%" height="44" role="img" aria-label={`Effect size interval for ${result.feature}`}>
              <line x1={160} y1={6} x2={160} y2={38} stroke="#9fb3b2" strokeDasharray="3 3" />
              <line x1={toX(result.ci_95_low)} y1={22} x2={toX(result.ci_95_high)} y2={22} stroke="#136b58" strokeWidth={4} strokeLinecap="round" />
              <circle cx={toX(result.mean_difference)} cy={22} r={5} fill="#0b4639" />
              <text x={160} y={42} textAnchor="middle" fontSize="9" fill="#60727a">0</text>
            </svg>
          </div>;
        })}
        <div className="notice">The prefilled values are synthetic. Statistical differences do not establish biological causation or clinical relevance. Provide independent observations and review assumptions before interpreting results.</div>
      </article>
    </section>

    {workspace && subgraph && <section className="card workflow-card">
      <h2>Knowledge graph explorer</h2>
      <p className="muted">{subgraph.node_count} nodes · {subgraph.edge_count} edges (Cytoscape.js-compatible subgraph). Click a node to inspect provenance.</p>
      <div className="graph-box">{renderGraphSvg(subgraph)}</div>
      {selectedNode && <div className="meta-row">
        <span className="pill">{selectedNode.data.type}</span>
        <strong>{selectedNode.data.label}</strong>
        {selectedNode.data.provider_id && <span>{selectedNode.data.provider_id}</span>}
        {selectedNode.data.url && <a href={selectedNode.data.url} target="_blank" rel="noreferrer">Open source ↗</a>}
      </div>}
    </section>}

    {workspace && <section className="card workflow-card">
      <h2>Research hypothesis review</h2>
      <p className="muted">Candidates state dataset associations only. Approval means inclusion in a research report, not clinical actionability.</p>
      {analysisRunId && <button className="button secondary-button" onClick={draftHypotheses}>Draft research hypotheses from this analysis</button>}
      <label className="field reviewer-field" htmlFor="reviewer-name">Reviewer display name<input id="reviewer-name" name="reviewer_name" value={reviewerName} onChange={event => setReviewerName(event.target.value)} minLength={2} maxLength={200} /></label>
      {hypotheses.length === 0 && <p className="muted">Run an analysis and draft candidates to begin review. The report records unavailable sections when no evidence or hypotheses exist.</p>}
      {hypotheses.map(hypothesis => <div className="record" key={hypothesis.id}>
        <p>{hypothesis.statement}</p><small>{hypothesis.evidence_status} | {hypothesis.review_status}</small>
        <div className="review-actions">
          <button className="button" disabled={reviewerName.length < 2} onClick={() => reviewHypothesis(hypothesis.id, "approve_for_research_report")}>Approve for report</button>
          <button className="button quiet-button" disabled={reviewerName.length < 2} onClick={() => reviewHypothesis(hypothesis.id, "reject")}>Reject</button>
          <button className="chip-button" type="button" onClick={() => loadEvidenceScore(hypothesis.id)}>View evidence score</button>
        </div>
        {evidenceScores[hypothesis.id] && <div className="meta-row">
          <span className="pill">Evidence strength: {evidenceScores[hypothesis.id].composite_strength_band} ({evidenceScores[hypothesis.id].composite_strength_score.toFixed(2)})</span>
          <span>Model confidence: {evidenceScores[hypothesis.id].model_confidence.toFixed(2)}</span>
          <span>Study quality: {evidenceScores[hypothesis.id].study_quality.toFixed(2)}</span>
          <span>Replication: {evidenceScores[hypothesis.id].replication_score.toFixed(2)}</span>
          {evidenceScores[hypothesis.id].is_synthetic_data && <span>(synthetic data capped at low)</span>}
        </div>}
      </div>)}
      <div className="review-actions">
        <button className="button" onClick={generateReport}>Generate structured report</button>
        {report && <>
          <button className="chip-button" type="button" onClick={() => setReportViewMode(m => m === "formatted" ? "json" : "formatted")}>{reportViewMode === "formatted" ? "Show raw JSON" : "Show formatted view"}</button>
          <button className="chip-button" type="button" onClick={downloadJsonReport}>Download JSON</button>
          <a className="chip-button" href={`${apiBase}/api/v1/workspaces/${workspace.id}/reports/${report.version}/markdown`} target="_blank" rel="noreferrer">Export Markdown ↗</a>
        </>}
      </div>
      {workflowError && <p className="error" role="alert">{workflowError}</p>}
      {workflowStatus && <div className="result">
        <strong>12-step reverse-engineering progress ({workflowStatus.completed_steps}/{workflowStatus.total_steps} completed)</strong>
        <div className="meta-row">
          {workflowStatus.steps.map(step => <span key={step.step} className={step.status === "completed" ? "pill" : "chip-button"}>{step.step}. {step.title}</span>)}
        </div>
      </div>}
      {report && <div className="result">
        <strong>Report version {report.version}</strong>
        {reportViewMode === "json" ? (
          <pre className="report-json">{JSON.stringify(report.content, null, 2)}</pre>
        ) : (
          <div>
            <div className="report-section"><h4>Executive summary</h4><p className="muted">{String(report.content.executive_summary ?? "")}</p></div>
            <div className="report-section"><h4>Research question</h4><p>{String(report.content.research_question ?? "")}</p></div>
            <div className="report-section"><h4>Limitations</h4><ul>{(Array.isArray(report.content.limitations) ? report.content.limitations : []).map((lim, i) => <li key={i}>{String(lim)}</li>)}</ul></div>
            <div className="report-section"><h4>Safety & review notice</h4><p className="muted">{String(report.content.safety_considerations ?? "")}</p></div>
          </div>
        )}
      </div>}
      <div className="result">
        <strong>Multi-agent verification workflow</strong>
        <p className="muted">Runs the 10-agent deterministic state machine across persisted sources, datasets, analyses, and hypotheses.</p>
        <button className="button secondary-button" disabled={pipelineBusy} onClick={runAgentPipeline}>{pipelineBusy ? "Running 10 agents…" : "Run 10-agent workflow"}</button>
        {pipelineResult && <div className="result">
          <div className="meta-row">
            <span className="pill">Status: {pipelineResult.overall_status}</span>
            <span>Agents: {pipelineResult.agent_count}</span>
            <span>Verified citations: {pipelineResult.verified_citation_count}</span>
            <span>KG triples: {pipelineResult.kg_triple_count}</span>
            <span>Safety gate: {pipelineResult.safety_passed ? "PASSED" : "BLOCKED"}</span>
          </div>
          {pipelineResult.trace.map(step => <div className="record" key={step.step_order}>
            <strong>{step.step_order}. {step.agent_name}</strong> <span className="pill">{step.status}</span>
            <small>{step.summary}</small>
          </div>)}
          {pipelineResult.critic_findings.length > 0 && <div className="notice">
            <strong>Scientific Critic findings:</strong>
            <ul>{pipelineResult.critic_findings.map((f, idx) => <li key={idx}>[{f.severity}] {f.message}</li>)}</ul>
          </div>}
        </div>}
      </div>
      {auditLogs.length > 0 && <div className="result">
        <strong>Audit trail ({auditLogs.length} recent events)</strong>
        {auditLogs.map(entry => <div className="record" key={entry.id}>
          <small>{entry.action} · actor: {entry.actor_id} · hash: {entry.payload_hash.slice(0, 12)}… · {new Date(entry.created_at).toLocaleString()}</small>
        </div>)}
      </div>}
    </section>}
    {workflowError && hypotheses.length === 0 && <p className="error" role="alert">{workflowError}</p>}
    <div className="notice">Evidence retrieval and computation are separate from validated medical outcomes. Do not use this prototype to make personal treatment decisions.</div>
  </main>;
}
