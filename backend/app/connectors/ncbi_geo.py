"""NCBI GEO (Gene Expression Omnibus) E-utilities REST connector."""

from datetime import UTC, datetime

import httpx

from app.connectors.base import ConnectorSearchResponse, ScientificRecord
from app.connectors.http_utils import ncbi_polite_params

NCBI_ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
NCBI_ESUMMARY_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"


def _parse_year(date_str: str | None) -> int | None:
    if not date_str:
        return None
    token = date_str.strip()[:4]
    return int(token) if token.isdigit() else None


async def search_geo(query: str, page_size: int = 10) -> ConnectorSearchResponse:
    """Search NCBI GEO DataSets (gds) and preserve accession metadata."""
    retrieved_at = datetime.now(UTC)
    polite = ncbi_polite_params()
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
            search_res = await client.get(
                NCBI_ESEARCH_URL,
                params={"db": "gds", "term": query, "retmode": "json", "retmax": page_size, **polite},
            )
            search_res.raise_for_status()
            search_payload = search_res.json().get("esearchresult", {})
            id_list: list[str] = search_payload.get("idlist", [])
            hit_count = int(search_payload.get("count", 0))
            if not id_list:
                return ConnectorSearchResponse(
                    provider="ncbi_geo",
                    provider_label="NCBI GEO",
                    query=query,
                    hit_count=hit_count,
                    returned_count=0,
                    retrieved_at=retrieved_at,
                    records=[],
                )
            summary_res = await client.get(
                NCBI_ESUMMARY_URL,
                params={"db": "gds", "id": ",".join(id_list), "retmode": "json"},
            )
            summary_res.raise_for_status()
            summary_payload = summary_res.json().get("result", {})
    except (httpx.HTTPError, ValueError) as exc:
        raise RuntimeError("NCBI GEO search failed; retry later or inspect provider status.") from exc

    records: list[ScientificRecord] = []
    for uid in id_list:
        item = summary_payload.get(uid)
        if not isinstance(item, dict):
            continue
        accession = item.get("accession") or uid
        records.append(
            ScientificRecord(
                provider="NCBI GEO",
                provider_id=str(accession),
                source="GEO",
                title=item.get("title"),
                summary=item.get("summary"),
                publication_year=_parse_year(item.get("pdat")),
                source_url=f"https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc={accession}",
                retrieved_at=retrieved_at,
                metadata={
                    "organism": item.get("taxon"),
                    "entry_type": item.get("entrytype"),
                    "sample_count": item.get("n_samples"),
                    "gpl": item.get("gpl"),
                },
            )
        )
    return ConnectorSearchResponse(
        provider="ncbi_geo",
        provider_label="NCBI GEO",
        query=query,
        hit_count=hit_count,
        returned_count=len(records),
        retrieved_at=retrieved_at,
        records=records,
    )
