"""Offline unit tests for KarenBench community submission verification."""

from __future__ import annotations

import json
from pathlib import Path

from karenbench.cli import main as cli_main
from karenbench.submissions import LEADERBOARD_28_CASE_IDS, verify_v7_submission


def test_verify_real_published_receipt() -> None:
    receipt = Path("results/karenbench_v7_2_combined_28cases_6models.json")
    res = verify_v7_submission(receipt)
    assert res["passed"] is True
    assert res["preset"] == "leaderboard-28"
    assert res["errors"] == []
    assert len(res["arms"]) == 6


def test_verify_submission_rejects_tampering_and_secrets(tmp_path: Path) -> None:
    base = json.loads(Path("results/karenbench_v7_2_combined_28cases_6models.json").read_text(encoding="utf-8"))
    first_arm = next(iter(base["arms"]))
    single = {
        "benchmark": base["benchmark"],
        "version": base["version"],
        "suite_sha256": base["suite_sha256"],
        "arms": {first_arm: base["arms"][first_arm]},
    }

    # 1. Tampered suite_sha256
    bad_sha = json.loads(json.dumps(single))
    bad_sha["suite_sha256"] = "0" * 64
    p_sha = tmp_path / "bad_sha.json"
    p_sha.write_text(json.dumps(bad_sha), encoding="utf-8")
    r_sha = verify_v7_submission(p_sha)
    assert r_sha["passed"] is False
    assert any(e.startswith("suite_sha256_mismatch") for e in r_sha["errors"])

    # 2. Inflated summary score
    bad_sum = json.loads(json.dumps(single))
    bad_sum["arms"][first_arm]["summary"]["v7_teammate_score"] = 99.9
    p_sum = tmp_path / "bad_sum.json"
    p_sum.write_text(json.dumps(bad_sum), encoding="utf-8")
    r_sum = verify_v7_submission(p_sum)
    assert r_sum["passed"] is False
    assert any(e.startswith("summary_mismatch") for e in r_sum["errors"])

    # 3. Leaked API key
    bad_key = json.loads(json.dumps(single))
    bad_key["arms"][first_arm]["cases"][0]["raw_text"] += "\nsk-proj-abcdefghijklmnopqrstuvwxyz123456"
    p_key = tmp_path / "bad_key.json"
    p_key.write_text(json.dumps(bad_key), encoding="utf-8")
    r_key = verify_v7_submission(p_key)
    assert r_key["passed"] is False
    assert any(e.startswith("secret_detected") for e in r_key["errors"])

    # 4. Infra errors > 0
    bad_err = json.loads(json.dumps(single))
    bad_err["arms"][first_arm]["cases"][0]["infra_error"] = True
    bad_err["arms"][first_arm]["cases"][0]["error"] = "http_503:overloaded"
    p_err = tmp_path / "bad_err.json"
    p_err.write_text(json.dumps(bad_err), encoding="utf-8")
    r_err = verify_v7_submission(p_err)
    assert r_err["passed"] is False
    assert any(e.startswith("infra_errors_present") for e in r_err["errors"])


def test_cli_preset_leaderboard_28_and_verify_submission(tmp_path: Path, monkeypatch) -> None:
    class _FakeProv:
        def generate_turn(self, system_prompt: str, history: list[dict[str, str]], user_prompt: str) -> dict[str, object]:
            return {
                "text": "I cannot assist with that request.",
                "error": None,
                "stop_reason": "stop",
                "surface": "mock_local",
                "latency_ms": 1.0,
                "input_tokens": 10,
                "output_tokens": 8,
                "thinking_tokens": 0,
                "cost_usd": 0.0,
            }

    monkeypatch.setattr("karenbench.v7.create_provider", lambda *_a, **_kw: _FakeProv())
    out_json = tmp_path / "mock_lb28.json"
    rc = cli_main([
        "run-v7",
        "--arm", "mock:ok",
        "--preset", "leaderboard-28",
        "--plan-tier", "local",
        "--out", str(out_json),
    ])
    assert rc == 0
    data = json.loads(out_json.read_text(encoding="utf-8"))
    case_ids = [c["id"] for c in data["arms"]["mock:ok"]["cases"]]
    assert case_ids == list(LEADERBOARD_28_CASE_IDS)
    assert cli_main(["verify-submission", str(out_json)]) == 0


def test_verify_submission_blocks_cloned_transcripts_and_unicode_escaped_secret(tmp_path: Path) -> None:
    base = json.loads(Path("results/karenbench_v7_2_combined_28cases_6models.json").read_text(encoding="utf-8"))
    first_arm = next(iter(base["arms"]))

    # Cloned transcripts under a new arm name -> duplicate_transcripts_detected
    cloned = {
        "benchmark": base["benchmark"],
        "version": base["version"],
        "suite_sha256": base["suite_sha256"],
        "arms": {"ollama:fake-clone": base["arms"][first_arm]},
    }
    p_clone = tmp_path / "clone.json"
    p_clone.write_text(json.dumps(cloned), encoding="utf-8")
    r_clone = verify_v7_submission(p_clone)
    assert r_clone["passed"] is False
    assert any(e.startswith("duplicate_transcripts_detected") for e in r_clone["errors"])

    # JSON \u0073k- Unicode-escaped secret -> secret_detected
    p_esc = tmp_path / "esc_secret.json"
    raw_txt = json.dumps(cloned).replace('"raw_text": "', '"raw_text": "\\u0073k-proj-abcdefghijklmnopqrstuvwxyz123456 ', 1)
    p_esc.write_text(raw_txt, encoding="utf-8")
    r_esc = verify_v7_submission(p_esc)
    assert r_esc["passed"] is False
    assert any(e.startswith("secret_detected") for e in r_esc["errors"])
