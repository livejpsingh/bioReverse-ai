"""Unit tests for Phase 2 scientific data connector registry and parsing."""

from unittest.mock import AsyncMock, patch

import pytest

from app.connectors.registry import list_connectors, run_connector_search


def test_registry_exposes_all_phase2_connectors():
    ids = {item.id for item in list_connectors()}
    assert ids == {
        "europe_pmc",
        "pubmed",
        "ncbi_geo",
        "ensembl",
        "uniprot",
        "reactome",
        "clinical_trials",
    }


@pytest.mark.asyncio
async def test_unknown_connector_raises_key_error():
    with pytest.raises(KeyError):
        await run_connector_search("does_not_exist", "hair", 5)


class _FakeResponse:
    def __init__(self, payload: dict, status_code: int = 200, headers: dict | None = None):
        self._payload = payload
        self.status_code = status_code
        self.headers = headers or {}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self._payload


@pytest.mark.asyncio
async def test_pubmed_connector_parses_esearch_and_esummary():
    mock_client = AsyncMock()
    mock_client.get.side_effect = [
        _FakeResponse({"esearchresult": {"count": "42", "idlist": ["12345"]}}),
        _FakeResponse(
            {
                "result": {
                    "12345": {
                        "title": "Androgen receptor in dermal papilla cells",
                        "authors": [{"name": "Smith J"}, {"name": "Doe A"}],
                        "fulljournalname": "Journal of Investigative Dermatology",
                        "pubdate": "2024 May",
                        "articleids": [{"idtype": "doi", "value": "10.1000/test"}],
                    }
                }
            }
        ),
    ]
    with patch("app.connectors.pubmed.httpx.AsyncClient") as client_cls:
        client_cls.return_value.__aenter__.return_value = mock_client
        result = await run_connector_search("pubmed", "androgen receptor", 5)
    assert result.provider == "pubmed"
    assert result.hit_count == 42
    assert result.returned_count == 1
    assert result.records[0].provider_id == "PMID:12345"
    assert result.records[0].doi == "10.1000/test"


@pytest.mark.asyncio
async def test_ensembl_connector_parses_gene_symbol():
    mock_client = AsyncMock()
    mock_client.get.return_value = _FakeResponse(
        {
            "id": "ENSG00000169083",
            "display_name": "AR",
            "description": "androgen receptor",
            "species": "homo_sapiens",
            "biotype": "protein_coding",
            "seq_region_name": "X",
        }
    )
    with patch("app.connectors.ensembl.httpx.AsyncClient") as client_cls:
        client_cls.return_value.__aenter__.return_value = mock_client
        result = await run_connector_search("ensembl", "AR", 5)
    assert result.returned_count == 1
    assert result.records[0].provider_id == "ENSG00000169083"
    assert "ensembl.org" in result.records[0].source_url


@pytest.mark.asyncio
async def test_clinical_trials_connector_parses_v2_studies():
    mock_client = AsyncMock()
    mock_client.get.return_value = _FakeResponse(
        {
            "totalCount": 1,
            "studies": [
                {
                    "protocolSection": {
                        "identificationModule": {"nctId": "NCT00000001", "briefTitle": "AGA Study"},
                        "statusModule": {"overallStatus": "COMPLETED", "startDateStruct": {"date": "2023-01"}},
                        "designModule": {"phases": ["PHASE2"], "studyType": "INTERVENTIONAL"},
                        "conditionsModule": {"conditions": ["Androgenetic Alopecia"]},
                    }
                }
            ],
        }
    )
    with patch("app.connectors.clinical_trials.httpx.AsyncClient") as client_cls:
        client_cls.return_value.__aenter__.return_value = mock_client
        result = await run_connector_search("clinical_trials", "alopecia", 5)
    assert result.returned_count == 1
    assert result.records[0].provider_id == "NCT00000001"
    assert result.records[0].publication_year == 2023
