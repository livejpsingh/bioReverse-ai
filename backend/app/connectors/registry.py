"""Central registry of official Phase 2 scientific data connectors."""

from collections.abc import Awaitable, Callable

from app.connectors.base import ConnectorInfo, ConnectorSearchResponse, ScientificRecord
from app.connectors.clinical_trials import search_clinical_trials
from app.connectors.ensembl import search_ensembl
from app.connectors.europe_pmc import search_literature
from app.connectors.ncbi_geo import search_geo
from app.connectors.pubmed import search_pubmed
from app.connectors.reactome import search_reactome
from app.connectors.uniprot import search_uniprot

SearchFn = Callable[[str, int], Awaitable[ConnectorSearchResponse]]


async def _search_europe_pmc_normalized(query: str, page_size: int = 10) -> ConnectorSearchResponse:
    response = await search_literature(query, page_size)
    records = [
        ScientificRecord(
            provider=item.provider,
            provider_id=item.provider_id,
            source=item.source,
            title=item.title,
            author_string=item.author_string,
            journal=item.journal,
            publication_year=item.publication_year,
            doi=item.doi,
            source_url=item.source_url,
            retrieved_at=item.retrieved_at,
            metadata={"pmid": item.pmid, "pmcid": item.pmcid, "publication_status": item.publication_status},
        )
        for item in response.records
    ]
    return ConnectorSearchResponse(
        provider="europe_pmc",
        provider_label="Europe PMC",
        query=response.query,
        hit_count=response.hit_count,
        returned_count=response.returned_count,
        retrieved_at=response.retrieved_at,
        records=records,
    )


CONNECTORS: dict[str, tuple[ConnectorInfo, SearchFn]] = {
    "europe_pmc": (
        ConnectorInfo(
            id="europe_pmc",
            label="Europe PMC",
            category="literature",
            description="Open-access and indexed biomedical literature search.",
            official_url="https://europepmc.org/",
        ),
        _search_europe_pmc_normalized,
    ),
    "pubmed": (
        ConnectorInfo(
            id="pubmed",
            label="PubMed",
            category="literature",
            description="NCBI PubMed citations via official E-utilities.",
            official_url="https://pubmed.ncbi.nlm.nih.gov/",
        ),
        search_pubmed,
    ),
    "ncbi_geo": (
        ConnectorInfo(
            id="ncbi_geo",
            label="NCBI GEO",
            category="omics",
            description="Gene Expression Omnibus public datasets and series.",
            official_url="https://www.ncbi.nlm.nih.gov/geo/",
        ),
        search_geo,
    ),
    "ensembl": (
        ConnectorInfo(
            id="ensembl",
            label="Ensembl",
            category="genomics",
            description="Human gene symbol lookup and genomic coordinates.",
            official_url="https://www.ensembl.org/",
        ),
        search_ensembl,
    ),
    "uniprot": (
        ConnectorInfo(
            id="uniprot",
            label="UniProt",
            category="proteomics",
            description="Reviewed and unreviewed human protein entries.",
            official_url="https://www.uniprot.org/",
        ),
        search_uniprot,
    ),
    "reactome": (
        ConnectorInfo(
            id="reactome",
            label="Reactome",
            category="pathways",
            description="Curated human biological pathway search.",
            official_url="https://reactome.org/",
        ),
        search_reactome,
    ),
    "clinical_trials": (
        ConnectorInfo(
            id="clinical_trials",
            label="ClinicalTrials.gov",
            category="clinical",
            description="Clinical study metadata and status via API v2.",
            official_url="https://clinicaltrials.gov/",
        ),
        search_clinical_trials,
    ),
}


def list_connectors() -> list[ConnectorInfo]:
    return [info for info, _ in CONNECTORS.values()]


async def run_connector_search(provider: str, query: str, page_size: int = 10) -> ConnectorSearchResponse:
    entry = CONNECTORS.get(provider)
    if entry is None:
        raise KeyError(f"Unknown connector provider: {provider}")
    _, search_fn = entry
    return await search_fn(query, page_size)
