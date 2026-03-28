"""Network and cloud exposure heuristics."""

from __future__ import annotations

import re

from app.schemas.regulatory_features import EvidenceItem, NetworkCloudSignals

_RULES: list[tuple[str, str, re.Pattern[str]]] = [
    ("network_connected", "network_connected", re.compile(r"\bnetwork(ed)?\b|\bconnectivity\b|\binternet\b|\bLAN\b|\bWAN\b", re.I)),
    ("cloud_backend", "cloud_backend", re.compile(r"\bcloud\b|\bAWS\b|\bAzure\b|\bGCP\b|\bSaaS\b", re.I)),
    ("remote_update", "remote_update", re.compile(r"\bremote\s+update\b|\bOTA\b|\bover[- ]the[- ]air\b", re.I)),
    ("wireless_interface", "wireless_interface", re.compile(r"\bwireless\b|\bWi[- ]?Fi\b|\bBluetooth\b|\bBLE\b", re.I)),
]


def extract_network_cloud(text: str, source: str | None = None) -> tuple[NetworkCloudSignals, list[EvidenceItem]]:
    if not text or not text.strip():
        return NetworkCloudSignals(), []

    nc = NetworkCloudSignals()
    evidence: list[EvidenceItem] = []

    for attr, rule_id, pat in _RULES:
        m = pat.search(text)
        if not m:
            continue
        setattr(nc, attr, True)
        evidence.append(
            EvidenceItem(
                rule_id=f"net:{rule_id}",
                field="network_cloud",
                snippet=m.group(0)[:500],
                confidence=0.75,
                source=source,
            )
        )

    return nc, evidence
