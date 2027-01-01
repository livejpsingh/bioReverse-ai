"""Ensembl REST API connector for human gene lookups."""

from datetime import UTC, datetime

import httpx

from app.connectors.base import ConnectorSearchResponse, ScientificRecord

ENSEMBL_LOOKUP_URL = "https://rest.ensembl.org/lookup/symbol/homo_sapiens"


async def search_ensembl(query: str, page_size: int = 10) -> ConnectorSearchResponse:
    """Lookup a human gene symbol via the official Ensembl REST API."""
    retrieved_at = datetime.now(UTC)
    symbol = query.strip().split()[0].upper()
    url = f"{ENSEMBL_LOOKUP_URL}/{symbol}"
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
            response = await client.get(url, headers={"Accept": "application/json"})
            if response.status_code == 404:
                return ConnectorSearchResponse(
                    provider="ensembl",
                    provider_label="Ensembl",
                    query=query,
                    hit_count=0,
                    returned_count=0,
                    retrieved_at=retrieved_at,
                    records=[],
                )
            response.raise_for_status()
            item = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise RuntimeError("Ensembl lookup failed; retry later or inspect provider status.") from exc

    gene_id = item.get("id")
    if not gene_id:
        return ConnectorSearchResponse(
            provider="ensembl",
            provider_label="Ensembl",
            query=query,
            hit_count=0,
            returned_count=0,
            retrieved_at=retrieved_at,
            records=[],
        )
    display_name = item.get("display_name") or symbol
    record = ScientificRecord(
        provider="Ensembl",
        provider_id=str(gene_id),
        source="ENSEMBL",
        title=f"{display_name} ({gene_id})",
        summary=item.get("description"),
        source_url=f"https://www.ensembl.org/Homo_sapiens/Gene/Summary?g={gene_id}",
        retrieved_at=retrieved_at,
        metadata={
            "species": item.get("species"),
            "biotype": item.get("biotype"),
            "chromosome": item.get("seq_region_name"),
            "start": item.get("start"),
            "end": item.get("end"),
            "assembly": item.get("assembly_name"),
        },
    )
    return ConnectorSearchResponse(
        provider="ensembl",
        provider_label="Ensembl",
        query=query,
        hit_count=1,
        returned_count=1,
        retrieved_at=retrieved_at,
        records=[record],
    )
