"""Unit tests for V2 SQLAlchemy models (import smoke)."""

from app.models.v2_project import AgentOutput, DeviceProfile, GraphEntity, Project, WorkflowRun


def test_v2_models_importable():
    assert Project.__tablename__ == "projects"
    assert DeviceProfile.__tablename__ == "device_profiles"
    assert WorkflowRun.__tablename__ == "workflow_runs"
    assert AgentOutput.__tablename__ == "agent_outputs"
    assert GraphEntity.__tablename__ == "graph_entities"
