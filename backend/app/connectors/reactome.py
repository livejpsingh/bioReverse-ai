"""Reactome Content Service REST connector."""

import re
from datetime import UTC, datetime

import httpx

from app.connectors.base import ConnectorSearchResponse, ScientificRecord

REACTOME_SEARCH_URL = "https://reactome.org/ContentService/search/query"
TAG_RE = re.compile(r"<[^>]+>")


def _strip_html(value: str | None) -> str | None:
    if not value:
        return None
    return TAG_RE.sub("", value).strip()


async def search_reactome(query: str, page_size: int = 10) -> ConnectorSearchResponse:
    """Search Reactome biological pathways via the official Content Service."""
    retrieved_at = datetime.now(UTC)
    params = {
        "query": query,
        "species": "Homo sapiens",
        "types": "Pathway",
        "cluster": "true",
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
            response = await client.get(REACTOME_SEARCH_URL, params=params)
            if response.status_code == 404:
                return ConnectorSearchResponse(
                    provider="reactome",
                    provider_label="Reactome",
                    query=query,
                    hit_count=0,
                    returned_count=0,
                    retrieved_at=retrieved_at,
                    records=[],
                )
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise RuntimeError("Reactome search failed; retry later or inspect provider status.") from exc

    records: list[ScientificRecord] = []
    hit_count = int(payload.get("numberOfMatches", 0))
    for group in payload.get("results", []):
        for entry in group.get("entries", []):
            st_id = entry.get("stId")
            if not st_id:
                continue
            species = ", ".join(entry.get("species", [])) or None
            records.append(
                ScientificRecord(
                    provider="Reactome",
                    provider_id=str(st_id),
                    source="REACTOME",
                    title=_strip_html(entry.get("name")),
                    summary=_strip_html(entry.get("summation")),
                    source_url=f"https://reactome.org/content/detail/{st_id}",
                    retrieved_at=retrieved_at,
                    metadata={
                        "species": species,
                        "compartment": entry.get("compartmentNames"),
                        "exact_type": entry.get("exactType"),
                    },
                )
            )
            if len(records) >= page_size:
                break
        if len(records) >= page_size:
            break
    return ConnectorSearchResponse(
        provider="reactome",
        provider_label="Reactome",
        query=query,
        hit_count=hit_count or len(records),
        returned_count=len(records),
        retrieved_at=retrieved_at,
        records=records,
    )
