"""Build evidence graph entities and edges from agent outputs."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models.v2_project import GraphEdge, GraphEntity
from app.schemas.v2 import PredicateGapPacket


def clear_project_graph(db: Session, project_id: str) -> None:
    db.execute(delete(GraphEdge).where(GraphEdge.project_id == project_id))
    db.execute(delete(GraphEntity).where(GraphEntity.project_id == project_id))


def _add_entity(
    db: Session,
    *,
    project_id: str,
    entity_type: str,
    external_ref: str | None,
    label: str | None,
    properties: dict[str, Any] | None,
    source_agent: str,
) -> GraphEntity:
    ent = GraphEntity(
        id=str(uuid.uuid4()),
        project_id=project_id,
        entity_type=entity_type,
        external_ref=external_ref,
        label=label,
        properties_json=properties,
        source_agent=source_agent,
    )
    db.add(ent)
    db.flush()
    return ent


def _add_edge(
    db: Session,
    *,
    project_id: str,
    from_id: str,
    to_id: str,
    edge_type: str,
    weight: float | None = None,
    citation_refs: dict[str, Any] | None = None,
) -> GraphEdge:
    edge = GraphEdge(
        id=str(uuid.uuid4()),
        project_id=project_id,
        from_entity_id=from_id,
        to_entity_id=to_id,
        edge_type=edge_type,
        weight=weight,
        citation_refs=citation_refs,
    )
    db.add(edge)
    return edge


def build_graph_from_packet(db: Session, project_id: str, packet: PredicateGapPacket) -> tuple[list[GraphEntity], list[GraphEdge]]:
    clear_project_graph(db, project_id)
    entities: list[GraphEntity] = []
    edges: list[GraphEdge] = []

    device = _add_entity(
        db,
        project_id=project_id,
        entity_type="device",
        external_ref=project_id,
        label=packet.device_profile.fields.device_description[:200] or "Subject device",
        properties=packet.device_profile.model_dump(mode="json"),
        source_agent="intake",
    )
    entities.append(device)

    for pc in packet.classification_candidates:
        ent = _add_entity(
            db,
            project_id=project_id,
            entity_type="product_code",
            external_ref=pc.product_code,
            label=pc.device_name,
            properties=pc.model_dump(mode="json"),
            source_agent="classification",
        )
        entities.append(ent)
        edges.append(
            _add_edge(
                db,
                project_id=project_id,
                from_id=device.id,
                to_id=ent.id,
                edge_type="similar_to",
                weight=pc.final_score,
                citation_refs={"citations": pc.citations},
            )
        )

    for pred in packet.predicate_candidates:
        ent = _add_entity(
            db,
            project_id=project_id,
            entity_type="predicate",
            external_ref=pred.k_number,
            label=pred.device_name,
            properties=pred.model_dump(mode="json"),
            source_agent="predicate",
        )
        entities.append(ent)
        edges.append(
            _add_edge(
                db,
                project_id=project_id,
                from_id=device.id,
                to_id=ent.id,
                edge_type="similar_to",
                weight=pred.final_score,
                citation_refs={"citations": pred.citations},
            )
        )

    if packet.evidence_gaps:
        for gap in packet.evidence_gaps.gaps:
            ent = _add_entity(
                db,
                project_id=project_id,
                entity_type="gap",
                external_ref=gap.gap_id,
                label=gap.title,
                properties=gap.model_dump(mode="json"),
                source_agent="evidence_gap",
            )
            entities.append(ent)
            edges.append(
                _add_edge(
                    db,
                    project_id=project_id,
                    from_id=device.id,
                    to_id=ent.id,
                    edge_type="missing",
                    citation_refs={"citations": [c.model_dump(mode="json") for c in gap.citations]},
                )
            )

    db.flush()
    return entities, edges
