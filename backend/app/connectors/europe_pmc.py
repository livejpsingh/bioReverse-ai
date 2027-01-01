"""Europe PMC REST search adapter."""

from datetime import UTC, datetime

import httpx
from pydantic import BaseModel, Field

EUROPE_PMC_SEARCH_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"


class LiteratureRecord(BaseModel):
    provider: str = "Europe PMC"
    provider_id: str
    source: str | None = None
    title: str | None = None
    author_string: str | None = None
    journal: str | None = None
    publication_year: int | None = None
    doi: str | None = None
    pmid: str | None = None
    pmcid: str | None = None
    source_url: str
    retrieved_at: datetime
    publication_status: str | None = None


class LiteratureSearchResponse(BaseModel):
    query: str
    hit_count: int
    returned_count: int
    retrieved_at: datetime
    records: list[LiteratureRecord]


async def search_literature(query: str, page_size: int = 10) -> LiteratureSearchResponse:
    """Search the official Europe PMC REST API and preserve returned source metadata."""
    retrieved_at = datetime.now(UTC)
    params = {
        "query": query,
        "format": "json",
        "resultType": "core",
        "pageSize": page_size,
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
            response = await client.get(EUROPE_PMC_SEARCH_URL, params=params)
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise RuntimeError("Europe PMC search failed; retry later or inspect provider status.") from exc

    records: list[LiteratureRecord] = []
    for item in payload.get("resultList", {}).get("result", []):
        source = item.get("source")
        provider_id = item.get("id")
        if not source or not provider_id:
            continue
        source_url = f"https://europepmc.org/article/{source}/{provider_id}"
        records.append(
            LiteratureRecord(
                provider_id=f"{source}:{provider_id}",
                source=source,
                title=item.get("title"),
                author_string=item.get("authorString"),
                journal=item.get("journalTitle"),
                publication_year=item.get("pubYear"),
                doi=item.get("doi"),
                pmid=item.get("pmid"),
                pmcid=item.get("pmcid"),
                source_url=source_url,
                retrieved_at=retrieved_at,
                publication_status=item.get("pubType"),
            )
        )
    return LiteratureSearchResponse(
        query=query,
        hit_count=int(payload.get("hitCount", 0)),
        returned_count=len(records),
        retrieved_at=retrieved_at,
        records=records,
    )
