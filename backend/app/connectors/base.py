"""Shared contracts and provenance schema for official scientific data connectors."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ScientificRecord(BaseModel):
    """Normalized record returned by any Phase 2 scientific connector."""

    provider: str
    provider_id: str
    source: str | None = None
    title: str | None = None
    summary: str | None = None
    author_string: str | None = None
    journal: str | None = None
    publication_year: int | None = None
    doi: str | None = None
    source_url: str
    retrieved_at: datetime
    metadata: dict[str, Any] = Field(default_factory=dict)


class ConnectorSearchResponse(BaseModel):
    provider: str
    provider_label: str
    query: str
    hit_count: int
    returned_count: int
    retrieved_at: datetime
    records: list[ScientificRecord]


class ConnectorInfo(BaseModel):
    id: str
    label: str
    category: str
    description: str
    official_url: str
    requires_api_key: bool = False
