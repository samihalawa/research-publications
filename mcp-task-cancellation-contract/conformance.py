#!/usr/bin/env python3
"""Generate the normative MCP task-cancellation conformance matrix.

Specification-derived fixture only. It does not test a live MCP server.
Python 3.9+, standard library only.
"""
import csv
import json
from pathlib import Path

OUT = Path(__file__).parent
PROFILES = ("core_2025_11_25", "extension_2026_07_28")
RACES = ("still_working", "completed_before_cancel", "failed_before_cancel")
TRANSPORTS = ("ack_received", "ack_lost")

def classify(profile, race, transport):
    if profile == "core_2025_11_25":
        if race == "still_working" and transport == "ack_received":
            return ("cancelled task response required; cancellation state is terminal",
                    "record cancelled task state; do not infer external side-effect rollback")
        if race != "still_working" and transport == "ack_received":
            return ("receiver must reject cancellation of terminal task with -32602",
                    "read terminal task/result if available; do not relabel as cancelled")
        return ("outcome unknown because response was lost",
                "retain task ID; reconcile with tasks/get if available; do not replay the original write")
    if transport == "ack_received":
        return ("empty acknowledgement; task may remain working or finish as completed/failed/cancelled",
                "record cancellation request acknowledged, not execution stopped; retain/reconcile task ID")
    return ("outcome unknown because acknowledgement was lost",
            "retain task ID and reconcile; do not infer cancellation; do not replay the original write")

def build():
    rows = []
    for profile in PROFILES:
        for race in RACES:
            for transport in TRANSPORTS:
                expected, action = classify(profile, race, transport)
                rows.append({
                    "profile": profile, "race": race, "transport": transport,
                    "normative_expectation": expected, "safe_client_action": action
                })
    assert len(rows) == 12
    assert len({(r["profile"], r["race"], r["transport"]) for r in rows}) == 12
    for race in ("completed_before_cancel", "failed_before_cancel"):
        expected, _ = classify("core_2025_11_25", race, "ack_received")
        assert "-32602" in expected
    for race in RACES:
        expected, action = classify("extension_2026_07_28", race, "ack_received")
        assert "empty acknowledgement" in expected
        assert "not execution stopped" in action
    for profile in PROFILES:
        for race in RACES:
            expected, action = classify(profile, race, "ack_lost")
            assert "unknown" in expected
            assert "do not replay" in action
    return rows

if __name__ == "__main__":
    rows = build()
    with (OUT / "conformance-matrix.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "fixture_type": "normative specification-derived enumeration",
        "rows": len(rows),
        "profiles": list(PROFILES),
        "races": list(RACES),
        "transport_outcomes": list(TRANSPORTS),
        "assertions": 4,
        "passed": True,
        "not_measured": ["server conformance", "model behaviour", "production incidence",
                         "latency", "duplicate side effects"]
    }
    (OUT / "fixture-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
