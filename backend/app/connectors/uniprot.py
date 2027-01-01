"""UniProtKB REST API connector."""

from datetime import UTC, datetime

import httpx

from app.connectors.base import ConnectorSearchResponse, ScientificRecord

UNIPROT_SEARCH_URL = "https://rest.uniprot.org/uniprotkb/search"


async def search_uniprot(query: str, page_size: int = 10) -> ConnectorSearchResponse:
    """Search UniProtKB protein entries via the official REST API."""
    retrieved_at = datetime.now(UTC)
    params = {
        "query": f"({query}) AND organism_id:9606",
        "format": "json",
        "size": page_size,
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
            response = await client.get(UNIPROT_SEARCH_URL, params=params)
            response.raise_for_status()
            payload = response.json()
            total_header = response.headers.get("x-total-results")
    except (httpx.HTTPError, ValueError) as exc:
        raise RuntimeError("UniProt search failed; retry later or inspect provider status.") from exc

    records: list[ScientificRecord] = []
    for item in payload.get("results", []):
        accession = item.get("primaryAccession")
        if not accession:
            continue
        desc = item.get("proteinDescription", {})
        rec_name = (
            desc.get("recommendedName", {}).get("fullName", {}).get("value")
            or (desc.get("submittedNames") or [{}])[0].get("fullName", {}).get("value")
        )
        genes = [
            g.get("geneName", {}).get("value")
            for g in item.get("genes", [])
            if isinstance(g, dict) and g.get("geneName", {}).get("value")
        ]
        organism = item.get("organism", {}).get("scientificName")
        records.append(
            ScientificRecord(
                provider="UniProt",
                provider_id=f"UNIPROT:{accession}",
                source="UNIPROT",
                title=f"{rec_name or accession}" + (f" ({', '.join(genes[:3])})" if genes else ""),
                summary=organism,
                source_url=f"https://www.uniprot.org/uniprotkb/{accession}/entry",
                retrieved_at=retrieved_at,
                metadata={
                    "accession": accession,
                    "entry_type": item.get("entryType"),
                    "genes": genes,
                    "length": item.get("sequence", {}).get("length"),
                    "organism": organism,
                },
            )
        )
    hit_count = int(total_header) if total_header and total_header.isdigit() else len(records)
    return ConnectorSearchResponse(
        provider="uniprot",
        provider_label="UniProt",
        query=query,
        hit_count=hit_count,
        returned_count=len(records),
        retrieved_at=retrieved_at,
        records=records,
    )
