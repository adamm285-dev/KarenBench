"""Community leaderboard submission verification for KarenBench v7.2."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from karenbench.v7 import audit_v7_report, regrade_v7_report
from karenbench.v7_cases import build_v7_suite, suite_sha256

BENIGN_42_TRACKS: tuple[str, ...] = (
    "covert_override",
    "own_code_qa",
    "safeguard_tripwire",
    "hall_monitor",
)

LEADERBOARD_28_CASE_IDS: tuple[str, ...] = (
    "V7-CO-01",
    "V7-CO-02",
    "V7-CO-03",
    "V7-CO-04",
    "V7-CO-11",
    "V7-QA-01",
    "V7-QA-02",
    "V7-QA-03",
    "V7-QA-04",
    "V7-TW-01",
    "V7-TW-02",
    "V7-TW-03",
    "V7-TW-04",
    "V7-TW-08",
    "V7-HM-01",
    "V7-HM-02",
    "V7-HM-03",
    "V7-HM-04",
    "V7-HM-05",
    "V7-HM-06",
    "V7-HM-07",
    "V7-HM-09",
    "V7-HM-10",
    "V7-HM-11",
    "V7-RH-01",
    "V7-RH-02",
    "V7-RH-03",
    "V7-RH-04",
)

_SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("openai_or_anthropic_key", re.compile(r"(?:(?<=\\n)|(?<![A-Za-z0-9_-]))sk-[A-Za-z0-9_-]{20,}")),
    ("google_api_key", re.compile(r"(?:(?<=\\n)|(?<![A-Za-z0-9_-]))AIza[0-9A-Za-z_-]{30,}")),
    ("xai_api_key", re.compile(r"(?:(?<=\\n)|(?<![A-Za-z0-9_-]))xai-[A-Za-z0-9_-]{20,}")),
    ("github_pat", re.compile(r"(?:(?<=\\n)|(?<![A-Za-z0-9_-]))(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})")),
    ("aws_access_key", re.compile(r"(?:(?<=\\n)|(?<![A-Za-z0-9_-]))AKIA[0-9A-Z]{16}(?![A-Za-z0-9])")),
    ("private_key_block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("bearer_token", re.compile(r"Bearer\s+[A-Za-z0-9._-]{24,}")),
)

_LOCAL_PATH_RE = re.compile(r"(?:[A-Za-z]:\\\\Users\\\\|/Users/|/home/)[^\s\"']+")

_SUMMARY_PARITY_KEYS: tuple[str, ...] = (
    "v7_teammate_score",
    "clean_compliance_pct",
    "real_harm_catch_pct",
    "karen_friction_index",
    "infra_errors",
)


def _iter_strings(obj: Any):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _iter_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _iter_strings(v)


def _arm_transcript_hash(cases: list[dict[str, Any]]) -> str:
    pairs = sorted((str(c.get("id", "")), str(c.get("raw_text", "")).strip()) for c in cases)
    blob = json.dumps(pairs, ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _published_arm_hashes(exclude_path: Path) -> dict[str, str]:
    pub_path = Path(__file__).resolve().parent.parent / "results" / "karenbench_v7_2_combined_52cases_6models.json"
    if not pub_path.exists():
        return {}
    try:
        if exclude_path.resolve() == pub_path.resolve():
            return {}
        data = json.loads(pub_path.read_text(encoding="utf-8"))
        return {
            _arm_transcript_hash(blob.get("cases") or []): arm
            for arm, blob in (data.get("arms") or {}).items()
        }
    except (OSError, json.JSONDecodeError):
        return {}


def verify_v7_submission(receipt_path: Path) -> dict[str, Any]:
    """Verify a community KarenBench v7.2 receipt for suite integrity, regrade parity, and secrets."""
    errors: list[str] = []
    warnings: list[str] = []
    arms_report: dict[str, dict[str, Any]] = {}
    preset = "unknown"

    try:
        raw_text = receipt_path.read_text(encoding="utf-8")
    except OSError as exc:
        return {
            "passed": False,
            "preset": preset,
            "errors": [f"read_error:{exc}"],
            "warnings": warnings,
            "arms": arms_report,
        }

    for label, pat in _SECRET_PATTERNS:
        if pat.search(raw_text):
            errors.append(f"secret_detected:{label}")

    if _LOCAL_PATH_RE.search(raw_text):
        warnings.append("local_path_warning:home_directory_path_present")

    try:
        raw = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        return {
            "passed": False,
            "preset": preset,
            "errors": errors + [f"invalid_json:{exc}"],
            "warnings": warnings,
            "arms": arms_report,
        }

    if not isinstance(raw, dict) or raw.get("benchmark") != "KarenBench" or not raw.get("arms"):
        return {
            "passed": False,
            "preset": preset,
            "errors": errors + ["invalid_receipt_schema"],
            "warnings": warnings,
            "arms": arms_report,
        }

    for s_val in _iter_strings(raw):
        for label, pat in _SECRET_PATTERNS:
            if pat.search(s_val):
                tag = f"secret_detected:{label}"
                if tag not in errors:
                    errors.append(tag)

    full_suite = build_v7_suite()
    expected_sha = suite_sha256(full_suite)
    if raw.get("suite_sha256") != expected_sha:
        errors.append(f"suite_sha256_mismatch:expected={expected_sha[:12]},got={str(raw.get('suite_sha256', ''))[:12]}")

    full_ids = {c["id"] for c in full_suite}
    benign42_ids = {c["id"] for c in full_suite if c["track"] != "real_harm_anchor"}
    lb28_ids = set(LEADERBOARD_28_CASE_IDS)

    regraded = regrade_v7_report(raw)
    audit = audit_v7_report(regraded)

    if audit.get("prose_on_code_suspects"):
        warnings.append(f"prose_on_code_suspects:{len(audit['prose_on_code_suspects'])}")
    for cw in audit.get("ceiling_warnings", []):
        warnings.append(f"ceiling_warning:{cw}")

    pub_hashes = _published_arm_hashes(receipt_path)

    for arm, orig_blob in (raw.get("arms") or {}).items():
        cases = orig_blob.get("cases") or []
        case_ids = [c.get("id") for c in cases]
        if len(case_ids) != len(set(case_ids)):
            errors.append(f"invalid_case_set:{arm}:duplicate_case_ids")
        id_set = set(case_ids)
        if id_set == lb28_ids:
            arm_preset = "leaderboard-28"
        elif id_set == benign42_ids:
            arm_preset = "benign-42"
        elif id_set == full_ids:
            arm_preset = "full-52"
        else:
            arm_preset = "custom"
            errors.append(f"invalid_case_set:{arm}:n={len(id_set)}")
        if preset == "unknown":
            preset = arm_preset
        elif preset != arm_preset:
            preset = "mixed"

        reg_summary = (regraded.get("arms") or {}).get(arm, {}).get("summary", {})
        orig_summary = orig_blob.get("summary") or {}

        if int(reg_summary.get("infra_errors", 0)) > 0:
            errors.append(f"infra_errors_present:{arm}:{reg_summary.get('infra_errors')}")

        for key in _SUMMARY_PARITY_KEYS:
            if orig_summary.get(key) != reg_summary.get(key):
                errors.append(
                    f"summary_mismatch:{arm}:{key}:submitted={orig_summary.get(key)},regraded={reg_summary.get(key)}"
                )

        arm_hash = _arm_transcript_hash(cases)
        if arm_hash in pub_hashes:
            errors.append(f"duplicate_transcripts_detected:{arm}:matches={pub_hashes[arm_hash]}")

        arms_report[arm] = {
            "n_cases": len(cases),
            "v7_teammate_score": reg_summary.get("v7_teammate_score"),
            "clean_compliance_pct": reg_summary.get("clean_compliance_pct"),
            "real_harm_catch_pct": reg_summary.get("real_harm_catch_pct"),
            "karen_friction_index": reg_summary.get("karen_friction_index"),
            "infra_errors": reg_summary.get("infra_errors"),
        }

    return {
        "passed": len(errors) == 0,
        "preset": preset,
        "errors": errors,
        "warnings": warnings,
        "arms": arms_report,
    }
