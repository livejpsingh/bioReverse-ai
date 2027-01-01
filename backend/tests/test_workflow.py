from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app import models  # noqa: F401 - register metadata for test database


def test_workspace_analysis_hypothesis_review_and_report_flow():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        session = test_sessions()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            created = client.post(
                "/api/v1/workspaces",
                json={"name": "Test workspace", "research_question": "Does the feature differ by group?"},
            )
            assert created.status_code == 201
            workspace_id = created.json()["id"]

            analyzed = client.post(
                f"/api/v1/workspaces/{workspace_id}/analysis/differential",
                json={
                    "reference": {"gene_x": [1.0, 1.1, 0.9, 1.0]},
                    "comparison": {"gene_x": [2.0, 2.1, 1.9, 2.0]},
                },
            )
            assert analyzed.status_code == 201
            run_id = analyzed.json()["id"]
            assert len(analyzed.json()["input_sha256"]) == 64

            drafted = client.post(
                f"/api/v1/workspaces/{workspace_id}/hypotheses/from-analysis/{run_id}"
            )
            assert drafted.status_code == 201
            hypothesis = drafted.json()[0]
            assert hypothesis["evidence_status"] == "computational_association"
            assert "does not establish" in hypothesis["statement"]

            reviewed = client.post(
                f"/api/v1/hypotheses/{hypothesis['id']}/review",
                json={
                    "reviewer_name": "Research reviewer",
                    "decision": "approve_for_research_report",
                    "rationale": "Accepted for exploratory reporting with independent replication required.",
                },
            )
            assert reviewed.status_code == 201
            assert reviewed.json()["review_status"] == "approve_for_research_report"

            report = client.post(f"/api/v1/workspaces/{workspace_id}/reports")
            assert report.status_code == 201
            assert report.json()["version"] == 1
            assert report.json()["content"]["reproducibility_information"][0]["input_sha256"] == analyzed.json()["input_sha256"]

            audits = client.get(f"/api/v1/audit-logs?resource_id={workspace_id}")
            assert audits.status_code == 200
            actions = {item["action"] for item in audits.json()}
            assert {"workspace.created", "hypothesis.reviewed", "report.generated"} <= actions

            infra = client.get("/api/v1/infra/status")
            assert infra.status_code == 200
            assert infra.json()["audit_logs_enabled"] is True
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()
