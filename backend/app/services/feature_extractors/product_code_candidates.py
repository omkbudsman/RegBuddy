"""Likely product code candidates via token overlap (deterministic, no ML)."""

from __future__ import annotations

import re
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.product_classification import ProductClassification
from app.schemas.regulatory_features import EvidenceItem, ProductCodeCandidate


def _tokens(s: str) -> set[str]:
    return {t.lower() for t in re.findall(r"[A-Za-z0-9]+", s) if len(t) > 2}


def rank_product_codes(
    query_text: str,
    db: Session,
    *,
    limit: int = 15,
) -> tuple[list[ProductCodeCandidate], list[EvidenceItem]]:
    """Score product codes by Jaccard-like overlap on device_name + generic_name.

    Scans all classification rows (ordered by ``product_code``) so ranking is complete
    and deterministic; FDA classification tables are typically modest in size.
    """
    if not query_text.strip():
        return [], []

    q = _tokens(query_text)
    if not q:
        return [], []

    rows = db.execute(
        select(ProductClassification).order_by(ProductClassification.product_code)
    ).scalars().all()
    scored: list[tuple[str, float, str, str | None, str | None]] = []

    for row in rows:
        blob = " ".join(
            x
            for x in (row.device_name, row.generic_name, row.product_code)
            if x
        )
        c = _tokens(blob)
        if not c:
            continue
        inter = len(q & c)
        union = len(q | c)
        j = inter / union if union else 0.0
        if j <= 0:
            continue
        scored.append((row.product_code, j, f"jaccard_overlap={j:.3f}", row.device_name, row.generic_name))

    scored.sort(key=lambda x: x[1], reverse=True)
    top = scored[:limit]

    candidates = [
        ProductCodeCandidate(
            product_code=pc,
            score=round(min(1.0, score), 4),
            rationale=rationale,
        )
        for pc, score, rationale, _, _ in top
    ]

    evidence: list[EvidenceItem] = []
    for pc, score, _, dn, gn in top[:5]:
        evidence.append(
            EvidenceItem(
                rule_id=f"pc_candidate:{pc}",
                field="likely_product_codes",
                snippet=f"{dn or ''} {gn or ''}"[:500].strip(),
                confidence=score,
                source="product_classifications",
            )
        )

    return candidates, evidence
