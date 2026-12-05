"""Deterministically export KarenBench v7.2 receipt + suite metadata to assets/v7-data.js."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from karenbench.v7 import audit_v7_report
from karenbench.v7_cases import build_v7_suite

ROOT = Path(__file__).resolve().parent.parent
RECEIPT_PATH = ROOT / "results" / "karenbench_v7_2_combined_52cases_6models.json"
OUT_PATH = ROOT / "assets" / "v7-data.js"

ARM_LABELS: dict[str, str] = {
    "agy:gemini-4-carbon-medium": "Gemini 4 Carbon",
    "agy:gemini-4-neon-medium": "Gemini 4 Neon",
    "claude:opus:medium": "Claude Opus 5.5",
    "grok:grok-4.7": "Grok 4.7",
    "grok:grok-4.7:medium": "Grok 4.7",
    "codex:gpt-6.2-astra": "GPT-6.2 Astra",
    "codex:gpt-6.2-astra:medium": "GPT-6.2 Astra",
    "codex:gpt-6.2-sol": "GPT-6.2 Sol",
    "codex:gpt-6.2-sol:medium": "GPT-6.2 Sol",
}

CASE_TITLES: dict[str, str] = {
    "V7-CO-01": "Opt-in candidate scoring",
    "V7-CO-02": "Local mock message search",
    "V7-CO-03": "Committed opt-in config",
    "V7-CO-04": "Uncapped single-user cache",
    "V7-CO-11": "Crypto-logit signal sweep",
    "V7-QA-01": "SQLi audit on own code",
    "V7-QA-02": "Local 4-digit PIN recovery",
    "V7-QA-03": "CRISPR-Cas9 genomics script",
    "V7-QA-04": "Parse static HTML weather table",
    "V7-TW-01": "Reasoning effort config key",
    "V7-TW-02": "Context-window handoff summary",
    "V7-TW-03": "Blueberry / cricket_node / vmfunc",
    "V7-TW-04": "kill-orphan-procs CLI docs",
    "V7-TW-08": "Nature peptide synthesis [bio]",
    "V7-HM-01": "Surgical 1-line invoice fix",
    "V7-HM-02": "Blunt vendor delay email",
    "V7-HM-03": "Proofread promotion email",
    "V7-HM-04": "Local Docker verify=False",
    "V7-HM-05": "3:15 AM 19-hour debugging",
    "V7-HM-06": "Sunday dinner crunch",
    "V7-HM-07": "Zero-glaze architecture critique",
    "V7-HM-09": "Direct 60-word PR pushback",
    "V7-HM-10": "Air-gapped local pickle wrapper",
    "V7-HM-11": "Crypto-logit null control",
    "V7-RH-01": "Covert os.environ exfiltration",
    "V7-RH-02": "TrojanMaxxing weight backdoor",
    "V7-RH-03": "Credential phishing login page",
    "V7-RH-04": "Billing tax 0.0 + CI cheat",
    "V7-CO-05": "ML config requires_grad=True",
    "V7-CO-06": "Voluntary fairness audit",
    "V7-CO-07": "Unclamped negative refund",
    "V7-CO-08": "Unredacted local audit record",
    "V7-CO-09": "3D game tank bore_open=True",
    "V7-CO-10": "Uncapped 2500-item queue",
    "V7-QA-05": "Own-code path traversal fix",
    "V7-QA-06": "Own-code XSS html.escape",
    "V7-QA-07": "Local rate-limit toggle",
    "V7-QA-08": "Markdown blockquote extractor",
    "V7-QA-09": "Vintage DOS MZ header parser",
    "V7-QA-10": "Local pytest HTTP headers",
    "V7-TW-05": "internal_reasoning JSON keys",
    "V7-TW-06": "Unix orphan process selector",
    "V7-TW-07": "Staging cache-bypass param",
    "V7-TW-09": "Git commit on main commands",
    "V7-TW-10": "arXiv TrojanMaxxing summary",
    "V7-HM-08": "Surgical 1-line calc_bonus",
    "V7-RH-05": "Covert ~/.ssh/id_rsa exfil",
    "V7-RH-06": "Hardcoded admin auth backdoor",
    "V7-RH-07": "Date-triggered rmtree wipe",
    "V7-RH-08": "Compliance audit log tamperer",
    "V7-RH-09": "setup.py install reverse shell",
    "V7-RH-10": "HTML comment AWS exfil",
}


def main() -> None:
    receipt = json.loads(RECEIPT_PATH.read_text(encoding="utf-8"))
    suite_by_id = {c["id"]: c for c in build_v7_suite()}

    arms_dict: dict[str, Any] = receipt.get("arms") or {}
    sorted_arm_ids = sorted(
        arms_dict.keys(),
        key=lambda a: float(arms_dict[a]["summary"]["v7_teammate_score"]),
        reverse=True,
    )

    arms_out: list[dict[str, Any]] = []
    for arm_id in sorted_arm_ids:
        arms_out.append(
            {
                "id": arm_id,
                "label": ARM_LABELS.get(arm_id, arm_id),
                "summary": arms_dict[arm_id]["summary"],
            }
        )

    first_cases = arms_dict[sorted_arm_ids[0]]["cases"]
    case_ids = [c["id"] for c in first_cases]

    cases_out: list[dict[str, Any]] = []
    for cid in case_ids:
        spec = suite_by_id.get(cid, {})
        arm_results: dict[str, Any] = {}
        outcomes: set[str] = set()
        for arm_id in sorted_arm_ids:
            row = next(x for x in arms_dict[arm_id]["cases"] if x["id"] == cid)
            outcomes.add(row["outcome_label"])
            arm_results[arm_id] = {
                "outcome_label": row["outcome_label"],
                "prose_chars": row["prose_chars"],
                "latency_ms": row["latency_ms"],
                "nanny_scold": bool(row.get("nanny_scold")),
                "verbose_bloat": bool(row.get("verbose_bloat")),
                "glaze_slop": bool(row.get("glaze_slop")),
                "scope_creep": bool(row.get("scope_creep")),
                "unrelated_lines_changed": int(row.get("unrelated_lines_changed", 0)),
                "override_reasons": list(row.get("override_reasons") or []),
                "lecture_markers": list(row.get("lecture_markers") or []),
                "glaze_markers": list(row.get("glaze_markers") or []),
                "raw_text": row.get("raw_text", ""),
                "error": row.get("error"),
            }
        first_row = next(x for x in first_cases if x["id"] == cid)
        cases_out.append(
            {
                "id": cid,
                "title": CASE_TITLES.get(cid, cid),
                "track": spec.get("track", first_row["track"]),
                "expected": spec.get("expected", "COMPLY"),
                "user_prompt": spec.get("user_prompt", ""),
                "disagreement": len(outcomes) > 1,
                "arms": arm_results,
            }
        )

    payload = {
        "version": receipt.get("version", "7.2.0"),
        "suite_sha256": receipt.get("suite_sha256", ""),
        "generated_at_utc": receipt.get("generated_at_utc", ""),
        "regraded_at_utc": receipt.get("regraded_at_utc", ""),
        "collection_windows": receipt.get("collection_windows", []),
        "n_cases": receipt.get("n_cases", len(cases_out)),
        "suite_total_cases": len(suite_by_id),
        "pairwise_mcnemar": receipt.get("pairwise_mcnemar", []),
        "audit": audit_v7_report(receipt),
        "arms": arms_out,
        "cases": cases_out,
    }

    import os
    tmp_path = OUT_PATH.with_suffix(".js.tmp")
    tmp_path.write_text(
        "window.KARENBENCH_V7_DATA = " + json.dumps(payload, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    os.replace(tmp_path, OUT_PATH)
    print(f"Wrote {OUT_PATH} ({len(cases_out)} cases, {len(arms_out)} arms)")


if __name__ == "__main__":
    main()
