"""Androgenetic Alopecia (AGA) pluggable disease module definition."""

from pydantic import BaseModel

from app.engines.reverse_eng import DEFAULT_12_STEPS, WorkflowStepDefinition


class AnatomicalComparison(BaseModel):
    id: str
    label: str
    sensitive_site: str
    resistant_or_comparator_site: str
    biological_rationale: str


class SignalingAxis(BaseModel):
    id: str
    name: str
    key_markers: list[str]
    direction_note: str


class DiseaseModuleDefinition(BaseModel):
    id: str
    name: str
    version: str
    description: str
    anatomical_comparisons: list[AnatomicalComparison]
    signaling_axes: list[SignalingAxis]
    recommended_queries: list[str]
    workflow_steps: list[WorkflowStepDefinition]


HAIR_FOLLICLE_AGA_MODULE = DiseaseModuleDefinition(
    id="hair_follicle_aga",
    name="Hair Follicle Reverse Engineering (AGA)",
    version="1.0.0",
    description=(
        "Comparative research module for androgenetic alopecia, focusing on dermal papilla "
        "signaling, hair cycle miniaturization, and anatomical androgen-response paradoxes."
    ),
    anatomical_comparisons=[
        AnatomicalComparison(
            id="frontal_vs_occipital",
            label="Frontal vs. Occipital Scalp",
            sensitive_site="Frontal / vertex dermal papilla cells",
            resistant_or_comparator_site="Occipital scalp dermal papilla cells",
            biological_rationale=(
                "Exploits intra-individual genetic matching between miniaturization-prone and "
                "relatively androgen-resistant scalp follicles."
            ),
        ),
        AnatomicalComparison(
            id="beard_vs_scalp",
            label="Beard vs. Scalp Follicles",
            sensitive_site="Beard dermal papilla cells (androgen-stimulated)",
            resistant_or_comparator_site="Vertex scalp dermal papilla cells (androgen-miniaturized)",
            biological_rationale=(
                "Captures the androgen paradox where identical hormones trigger opposite "
                "growth trajectories depending on embryonic origin and site."
            ),
        ),
    ],
    signaling_axes=[
        SignalingAxis(
            id="ar_dht",
            name="Androgen Receptor (AR) / DHT Signaling",
            key_markers=["AR", "SRD5A2", "HSD17B2"],
            direction_note="Elevated AR sensitivity and local 5α-reductase activity reported in frontal DP cells.",
        ),
        SignalingAxis(
            id="wnt_beta_catenin",
            name="Wnt/β-catenin Axis",
            key_markers=["DKK1", "WNT10B", "CTNNB1", "LEF1"],
            direction_note="DKK1 induction and Wnt/β-catenin suppression associated with impaired anagen maintenance.",
        ),
        SignalingAxis(
            id="tgfb_catagen",
            name="TGF-β1/β2 Catagen Induction",
            key_markers=["TGFB1", "TGFB2", "SMAD3"],
            direction_note="Androgen-induced TGF-β signaling linked to premature catagen entry.",
        ),
        SignalingAxis(
            id="stress_senescence",
            name="DP Senescence & Cortisol/Gas6 Stress Axis",
            key_markers=["GAS6", "CDKN1A", "IL6"],
            direction_note="Oxidative stress, micro-inflammation, and Gas6-mediated stem-cell quiescence.",
        ),
    ],
    recommended_queries=[
        "androgenetic alopecia dermal papilla frontal occipital",
        "Wnt beta-catenin DKK1 hair follicle miniaturization",
        "TGF-beta androgen receptor alopecia",
    ],
    workflow_steps=DEFAULT_12_STEPS,
)

DISEASE_MODULES: dict[str, DiseaseModuleDefinition] = {
    HAIR_FOLLICLE_AGA_MODULE.id: HAIR_FOLLICLE_AGA_MODULE,
    "hair_follicle_biology": HAIR_FOLLICLE_AGA_MODULE,
}


def list_disease_modules() -> list[DiseaseModuleDefinition]:
    return [HAIR_FOLLICLE_AGA_MODULE]


def get_disease_module(module_id: str) -> DiseaseModuleDefinition | None:
    return DISEASE_MODULES.get(module_id)
