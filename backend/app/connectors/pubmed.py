"""NCBI PubMed E-utilities REST connector."""

from datetime import UTC, datetime

import httpx

from app.connectors.base import ConnectorSearchResponse, ScientificRecord
from app.connectors.http_utils import ncbi_polite_params

NCBI_ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
NCBI_ESUMMARY_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"


def _parse_year(pubdate: str | None) -> int | None:
    if not pubdate:
        return None
    token = pubdate.strip().split(" ", 1)[0]
    return int(token) if token.isdigit() and len(token) == 4 else None


def _extract_doi(article_ids: list[dict] | None) -> str | None:
    for item in article_ids or []:
        if item.get("idtype") == "doi" and item.get("value"):
            return str(item["value"])
    return None


async def search_pubmed(query: str, page_size: int = 10) -> ConnectorSearchResponse:
    """Search PubMed via NCBI E-utilities esearch + esummary."""
    retrieved_at = datetime.now(UTC)
    polite = ncbi_polite_params()
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
            search_res = await client.get(
                NCBI_ESEARCH_URL,
                params={"db": "pubmed", "term": query, "retmode": "json", "retmax": page_size, **polite},
            )
            search_res.raise_for_status()
            search_payload = search_res.json().get("esearchresult", {})
            id_list: list[str] = search_payload.get("idlist", [])
            hit_count = int(search_payload.get("count", 0))
            if not id_list:
                return ConnectorSearchResponse(
                    provider="pubmed",
                    provider_label="PubMed",
                    query=query,
                    hit_count=hit_count,
                    returned_count=0,
                    retrieved_at=retrieved_at,
                    records=[],
                )
            summary_res = await client.get(
                NCBI_ESUMMARY_URL,
                params={"db": "pubmed", "id": ",".join(id_list), "retmode": "json"},
            )
            summary_res.raise_for_status()
            summary_payload = summary_res.json().get("result", {})
    except (httpx.HTTPError, ValueError) as exc:
        raise RuntimeError("PubMed search failed; retry later or inspect provider status.") from exc

    records: list[ScientificRecord] = []
    for pmid in id_list:
        item = summary_payload.get(pmid)
        if not isinstance(item, dict):
            continue
        authors = [a.get("name") for a in item.get("authors", []) if isinstance(a, dict) and a.get("name")]
        author_string = ", ".join(authors[:5]) + (" et al." if len(authors) > 5 else "") if authors else None
        records.append(
            ScientificRecord(
                provider="PubMed",
                provider_id=f"PMID:{pmid}",
                source="MED",
                title=item.get("title"),
                author_string=author_string,
                journal=item.get("fulljournalname") or item.get("source"),
                publication_year=_parse_year(item.get("pubdate")),
                doi=_extract_doi(item.get("articleids")),
                source_url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                retrieved_at=retrieved_at,
                metadata={"pmid": pmid, "pubtype": item.get("pubtype")},
            )
        )
    return ConnectorSearchResponse(
        provider="pubmed",
        provider_label="PubMed",
        query=query,
        hit_count=hit_count,
        returned_count=len(records),
        retrieved_at=retrieved_at,
        records=records,
    )
