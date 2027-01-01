"""Centralized runtime configuration for BioReverse AI."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    organization_id: str
    cors_origins: list[str]
    redis_url: str | None
    neo4j_uri: str | None
    neo4j_user: str | None
    neo4j_password: str | None
    s3_endpoint_url: str | None
    s3_bucket: str


def load_settings() -> Settings:
    origins = [
        origin.strip()
        for origin in os.getenv("BIOREVERSE_CORS_ORIGINS", "http://localhost:3000").split(",")
        if origin.strip()
    ]
    return Settings(
        database_url=os.getenv("BIOREVERSE_DATABASE_URL", "sqlite:///./bioreverse_dev.db"),
        organization_id=os.getenv("BIOREVERSE_ORGANIZATION_ID", "local-development"),
        cors_origins=origins,
        redis_url=os.getenv("BIOREVERSE_REDIS_URL") or None,
        neo4j_uri=os.getenv("BIOREVERSE_NEO4J_URI") or None,
        neo4j_user=os.getenv("BIOREVERSE_NEO4J_USER") or None,
        neo4j_password=os.getenv("BIOREVERSE_NEO4J_PASSWORD") or None,
        s3_endpoint_url=os.getenv("BIOREVERSE_S3_ENDPOINT_URL") or None,
        s3_bucket=os.getenv("BIOREVERSE_S3_BUCKET", "bioreverse-artifacts"),
    )


settings = load_settings()
