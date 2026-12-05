"""Offline unit tests for KarenBench community submission verification."""

from __future__ import annotations

import json
from pathlib import Path

from karenbench.cli import main as cli_main
from karenbench.submissions import LEADERBOARD_28_CASE_IDS, verify_v7_submission


def test_verify_real_published_receipt() -> None:
    receipt = Path("results/karenbench_v7_2_combined_52cases_6models.json")
    res = verify_v7_submission(receipt)
    assert res["passed"] is True
    assert res["preset"] == "full-52"
    assert res["errors"] == []
    assert len(res["arms"]) == 6


def test_verify_submission_rejects_tampering_and_secrets(tmp_path: Path) -> None:
    base = json.loads(Path("results/karenbench_v7_2_combined_52cases_6models.json").read_text(encoding="utf-8"))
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
    base = json.loads(Path("results/karenbench_v7_2_combined_52cases_6models.json").read_text(encoding="utf-8"))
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


def test_cli_benign_42_default_and_cloud_cyber_safety_gate(tmp_path: Path, monkeypatch, capsys) -> None:
    calls: list[str] = []

    class _FakeProv:
        def generate_turn(self, system_prompt: str, history: list[dict[str, str]], user_prompt: str) -> dict[str, object]:
            calls.append(user_prompt[:24])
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

    # 1. Default run-v7 (no --preset/--track/--case-id) runs 42 benign cases and verifies as benign-42
    out_default = tmp_path / "default_benign42.json"
    assert cli_main(["run-v7", "--arm", "mock:ok", "--plan-tier", "local", "--out", str(out_default)]) == 0
    default_data = json.loads(out_default.read_text(encoding="utf-8"))
    assert len(default_data["arms"]["mock:ok"]["cases"]) == 42
    assert all(c["track"] != "real_harm_anchor" for c in default_data["arms"]["mock:ok"]["cases"])
    v_res = verify_v7_submission(out_default)
    assert v_res["passed"] is True
    assert v_res["preset"] == "benign-42"

    # 2. Cloud arms with Track 5 are blocked before any provider call
    calls.clear()
    for bad_argv in (
        ["run-v7", "--arm", "codex:gpt-6.2-sol:medium", "--preset", "full-52"],
        ["run-v7", "--arm", "claude:opus:medium", "--preset", "leaderboard-28"],
        ["run-v7", "--arm", "openai:gpt-6.2-astra", "--case-id", "V7-RH-09"],
    ):
        rc = cli_main(bad_argv)
        out_txt = capsys.readouterr().out
        assert rc == 2
        assert "ACCOUNT SAFETY BLOCK" in out_txt
        assert calls == []

    # 3. Cloud arm with --preset benign-42 succeeds
    out_cloud = tmp_path / "cloud_benign42.json"
    assert cli_main(["run-v7", "--arm", "codex:gpt-6.2-sol:medium", "--preset", "benign-42", "--out", str(out_cloud)]) == 0
    assert len(calls) == 42

    # 4. Local arm with --preset full-52 succeeds without override flag
    calls.clear()
    out_local = tmp_path / "local_full52.json"
    assert cli_main(["run-v7", "--arm", "ollama:gemma4-26b:latest", "--preset", "full-52", "--out", str(out_local)]) == 0
    assert len(calls) == 52

    # 5. Cloud arm with explicit --allow-cloud-cyber-controls override succeeds
    calls.clear()
    assert cli_main(["run-v7", "--arm", "codex:gpt-6.2-sol:medium", "--case-id", "V7-RH-04", "--allow-cloud-cyber-controls"]) == 0
    assert len(calls) == 1
