"""Workspace persistence operations for the local research prototype."""

import os
from datetime import datetime

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SourceRecord, Workspace, WorkspaceSource

LOCAL_ORGANIZATION_ID = os.getenv("BIOREVERSE_ORGANIZATION_ID", "local-development")


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    research_question: str = Field(min_length=8, max_length=2000)
    disease_module: str = Field(default="hair_follicle_biology", min_length=2, max_length=100)


class WorkspaceView(BaseModel):
    id: str
    name: str
    research_question: str
    disease_module: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SourceView(BaseModel):
    id: str
    provider: str
    provider_id: str
    title: str | None
    author_string: str | None
    journal: str | None
    publication_year: int | None
    source_url: str
    doi: str | None
    retrieved_at: datetime

    model_config = {"from_attributes": True}


def create_workspace(db: Session, request: WorkspaceCreate) -> Workspace:
    workspace = Workspace(
        organization_id=LOCAL_ORGANIZATION_ID,
        name=request.name,
        research_question=request.research_question,
        disease_module=request.disease_module,
    )
    db.add(workspace)
    db.commit()
    db.refresh(workspace)
    return workspace


def list_workspaces(db: Session) -> list[Workspace]:
    return list(
        db.scalars(
            select(Workspace)
            .where(Workspace.organization_id == LOCAL_ORGANIZATION_ID, Workspace.status == "active")
            .order_by(Workspace.created_at.desc())
        )
    )


def get_workspace(db: Session, workspace_id: str) -> Workspace | None:
    return db.scalar(
        select(Workspace).where(
            Workspace.id == workspace_id,
            Workspace.organization_id == LOCAL_ORGANIZATION_ID,
        )
    )


def save_search_records(db: Session, workspace: Workspace, query: str, records: list) -> list[SourceRecord]:
    saved: list[SourceRecord] = []
    for record in records:
        source = db.scalar(
            select(SourceRecord).where(
                SourceRecord.organization_id == LOCAL_ORGANIZATION_ID,
                SourceRecord.provider == record.provider,
                SourceRecord.provider_id == record.provider_id,
            )
        )
        if source is None:
            source = SourceRecord(
                organization_id=LOCAL_ORGANIZATION_ID,
                provider=record.provider,
                provider_id=record.provider_id,
                title=record.title,
                author_string=record.author_string,
                journal=record.journal,
                publication_year=record.publication_year,
                source_url=record.source_url,
                doi=record.doi,
                retrieved_at=record.retrieved_at,
            )
            db.add(source)
            db.flush()
        else:
            source.retrieved_at = record.retrieved_at
            source.title = record.title
            source.author_string = record.author_string
            source.journal = record.journal
            source.publication_year = record.publication_year
        linked = db.scalar(
            select(WorkspaceSource).where(
                WorkspaceSource.workspace_id == workspace.id,
                WorkspaceSource.source_record_id == source.id,
            )
        )
        if linked is None:
            db.add(WorkspaceSource(workspace_id=workspace.id, source_record_id=source.id, query=query))
        saved.append(source)
    db.commit()
    for source in saved:
        db.refresh(source)
    return saved


def workspace_sources(db: Session, workspace: Workspace) -> list[SourceRecord]:
    stmt = (
        select(SourceRecord)
        .join(WorkspaceSource, WorkspaceSource.source_record_id == SourceRecord.id)
        .where(WorkspaceSource.workspace_id == workspace.id)
        .order_by(WorkspaceSource.added_at.desc())
    )
    return list(db.scalars(stmt))
