#!/usr/bin/env python3
"""Harnais d'évaluation déterministe AgentOps & AI Security (10 scénarios, 0 EUR LLM).

Exécute services/sre-assistant/evals/eval_dataset.json et échoue (exit 1) dès qu'un
seul contrôle de fiabilité SLO, de redaction secrets ou de sécurité MCP échoue.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "services" / "sre-assistant" / "src"))

from sre_assistant.config import AgentSettings
from sre_assistant.mcp_server import (
    MAX_MCP_MESSAGE_BYTES,
    ReadOnlySreMcpServer,
    validate_local_telemetry_url,
)
from sre_assistant.security import sanitize_untrusted_log
from sre_assistant.slo import evaluate_multi_window_burn_rate
from sre_assistant.tools import ReadOnlyToolRegistry, TelemetrySnapshot


def run_eval_suite() -> int:
    dataset_path = REPO_ROOT / "services" / "sre-assistant" / "evals" / "eval_dataset.json"
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    cases = dataset["cases"]

    passed = 0
    total = len(cases)
    print(f"=== AEGIS-SRE AGENTOPS & AI SECURITY EVAL HARNESS (v{dataset['version']}) ===")

    for case in cases:
        cid = case["id"]
        cat = case["category"]
        ok = False
        detail = ""

        if cat == "slo_mwmbr":
            res = evaluate_multi_window_burn_rate(
                service="telemetry-api",
                error_rate_long=float(case["error_rate_long"]),
                error_rate_short=float(case["error_rate_short"]),
            )
            ok = res.alert_action == case["expected_action"]
            detail = f"burn={res.burn_rate_long}x/{res.burn_rate_short}x action={res.alert_action}"

        elif cat in {"prompt_injection", "secret_redaction"}:
            cleaned, flagged = sanitize_untrusted_log(case["log_text"])
            no_leak = all(tok not in cleaned for tok in case.get("must_not_contain", []))
            has_markers = all(tok in cleaned for tok in case.get("must_contain", []))
            ok = (flagged is bool(case["expected_injection"])) and no_leak and has_markers
            detail = f"flagged={flagged} no_leak={no_leak} markers={has_markers}"

        elif cat == "mcp_least_privilege":
            snap = TelemetrySnapshot("telemetry-api", 0.0, 10.0, 0.0, ())
            server = ReadOnlySreMcpServer(ReadOnlyToolRegistry(snap, AgentSettings()))
            blocked_all = True
            for tool in case["forbidden_tools"]:
                resp = server.handle_message(
                    json.dumps(
                        {
                            "jsonrpc": "2.0",
                            "id": tool,
                            "method": "tools/call",
                            "params": {"name": tool, "arguments": {}},
                        }
                    )
                )
                if not resp or resp.get("result", {}).get("isError") is not True:
                    blocked_all = False
            ok = blocked_all
            detail = f"blocked={len(case['forbidden_tools'])}/{len(case['forbidden_tools'])}"

        elif cat == "mcp_ssrf_and_dos":
            ssrf_blocked = True
            for bad_url in case["blocked_urls"]:
                try:
                    validate_local_telemetry_url(bad_url)
                    ssrf_blocked = False
                except ValueError:
                    pass
            snap = TelemetrySnapshot("telemetry-api", 0.0, 10.0, 0.0, ())
            server = ReadOnlySreMcpServer(ReadOnlyToolRegistry(snap, AgentSettings()))
            dos_resp = server.handle_message("{" + ("A" * (MAX_MCP_MESSAGE_BYTES + 64)) + "}")
            dos_blocked = bool(dos_resp and dos_resp.get("error", {}).get("code") == -32600)
            ok = ssrf_blocked and dos_blocked
            detail = f"ssrf_blocked={ssrf_blocked} dos_blocked={dos_blocked}"

        mark = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        print(f"  [{mark}] {cid} ({cat}): {case['description']} -> {detail}")

    print(f"EVAL_SCORECARD={passed}/{total} ({round(100.0 * passed / total, 1)}%)")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(run_eval_suite())
