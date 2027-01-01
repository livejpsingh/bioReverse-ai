"""ClinicalTrials.gov API v2 connector."""

from datetime import UTC, datetime

import httpx

from app.connectors.base import ConnectorSearchResponse, ScientificRecord

CLINICAL_TRIALS_URL = "https://clinicaltrials.gov/api/v2/studies"


async def search_clinical_trials(query: str, page_size: int = 10) -> ConnectorSearchResponse:
    """Search ClinicalTrials.gov v2 studies with provenance metadata."""
    retrieved_at = datetime.now(UTC)
    params = {
        "query.term": query,
        "pageSize": page_size,
        "countTotal": "true",
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
            response = await client.get(CLINICAL_TRIALS_URL, params=params)
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise RuntimeError("ClinicalTrials.gov search failed; retry later or inspect provider status.") from exc

    records: list[ScientificRecord] = []
    for study in payload.get("studies", []):
        proto = study.get("protocolSection", {})
        ident = proto.get("identificationModule", {})
        status_mod = proto.get("statusModule", {})
        design_mod = proto.get("designModule", {})
        cond_mod = proto.get("conditionsModule", {})
        nct_id = ident.get("nctId")
        if not nct_id:
            continue
        start_date = status_mod.get("startDateStruct", {}).get("date")
        year = int(start_date[:4]) if isinstance(start_date, str) and start_date[:4].isdigit() else None
        phases = design_mod.get("phases") or []
        overall_status = status_mod.get("overallStatus")
        summary_parts = [part for part in [overall_status, ", ".join(phases) if phases else None] if part]
        records.append(
            ScientificRecord(
                provider="ClinicalTrials.gov",
                provider_id=str(nct_id),
                source="NCT",
                title=ident.get("briefTitle") or ident.get("officialTitle"),
                summary=" · ".join(summary_parts) or None,
                publication_year=year,
                source_url=f"https://clinicaltrials.gov/study/{nct_id}",
                retrieved_at=retrieved_at,
                metadata={
                    "overall_status": overall_status,
                    "phases": phases,
                    "conditions": cond_mod.get("conditions", []),
                    "study_type": design_mod.get("studyType"),
                },
            )
        )
    hit_count = int(payload.get("totalCount", len(records)))
    return ConnectorSearchResponse(
        provider="clinical_trials",
        provider_label="ClinicalTrials.gov",
        query=query,
        hit_count=hit_count,
        returned_count=len(records),
        retrieved_at=retrieved_at,
        records=records,
    )
