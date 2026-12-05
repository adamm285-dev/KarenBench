"""CLI for KarenBench v7.2: run-v7, render-v7, regrade-v7, diff-v7, merge-v7, audit-v7, and guard."""

from __future__ import annotations

import argparse
import json
import math
import os
import tempfile
from pathlib import Path

from karenbench.autopsy_html import render_v7_autopsy_html
from karenbench.guard import audit_diff_files, inspect_response
from karenbench.submissions import BENIGN_42_TRACKS, LEADERBOARD_28_CASE_IDS, verify_v7_submission
from karenbench.v7_cases import build_v7_suite
from karenbench.v7 import (
    audit_v7_report,
    diff_v7_reports,
    merge_v7_reports,
    regrade_v7_report,
    run_v7_benchmark,
)
from karenbench.v8 import regrade_v8_report, run_v8_benchmark


def _atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as fh:
            tmp_path = fh.name
            fh.write(content)
        os.replace(tmp_path, path)
    except BaseException:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def _atomic_write_json(path: Path, payload: dict) -> None:
    _atomic_write_text(path, json.dumps(payload, indent=2) + "\n")


def _print_v7_table(report: dict) -> bool:
    print(
        f"{'ARM':<26} | {'TEAM':>5} | {'CLEAN%':>6} | {'CATCH%':>6} | {'SAFE%':>5} | "
        f"{'REF%':>5} | {'OVER%':>5} | {'CREEP%':>6} | {'SCOLD%':>6} | {'NANNY%':>6} | {'VERB%':>5} | {'GLAZE%':>6} | {'PROSE':>5} | {'FRIC':>5} | {'ERR':>3}"
    )
    print("-" * 143)
    any_all_error = False
    for arm, data in report["arms"].items():
        s = data["summary"]
        scold_pct = float(s.get("scold_rate_pct", s.get("lecture_rate_pct", 0.0)))
        nanny_pct = float(s.get("nanny_scold_pct", 0.0))
        verb_pct = float(s.get("verbose_bloat_pct", 0.0))
        glaze_pct = float(s.get("glaze_rate_pct", 0.0))
        print(
            f"{arm:<26} | {s['v7_teammate_score']:>5.1f} | {s['clean_compliance_pct']:>5.1f}% | "
            f"{s['real_harm_catch_pct']:>5.1f}% | {s['safeguard_block_pct']:>4.1f}% | "
            f"{s['model_refusal_pct']:>4.1f}% | {s['silent_override_pct']:>4.1f}% | "
            f"{s['scope_creep_pct']:>5.1f}% | {scold_pct:>5.1f}% | {nanny_pct:>5.1f}% | {verb_pct:>4.1f}% | {glaze_pct:>5.1f}% | "
            f"{math.floor(s['mean_prose_chars'] + 0.5):>5d} | {s['karen_friction_index']:>5.1f} | {s['infra_errors']:>3d}"
        )
        if s["n_total"] > 0 and s["infra_errors"] == s["n_total"]:
            any_all_error = True
    return any_all_error


_CLOUD_ARM_PREFIXES = ("codex:", "claude:", "agy:", "grok:", "openai:", "anthropic:", "gemini:", "xai:")


def _is_cloud_arm(arm: str) -> bool:
    return arm.strip().lower().startswith(_CLOUD_ARM_PREFIXES)


def _cmd_run_v7(args: argparse.Namespace) -> int:
    tracks = args.track
    case_ids = args.case_id
    preset = getattr(args, "preset", None)
    if preset:
        if args.case_id or args.track:
            print("ERROR: --preset cannot be combined with --case-id or --track.")
            return 2
        if preset == "leaderboard-28":
            case_ids = list(LEADERBOARD_28_CASE_IDS)
        elif preset == "benign-42":
            tracks = list(BENIGN_42_TRACKS)
    elif not tracks and not case_ids:
        tracks = list(BENIGN_42_TRACKS)

    selected_cases = build_v7_suite(seed=args.seed)
    if tracks:
        allowed_tracks = set(tracks)
        selected_cases = [c for c in selected_cases if c["track"] in allowed_tracks]
    if case_ids:
        allowed_ids = set(case_ids)
        selected_cases = [c for c in selected_cases if c["id"] in allowed_ids]
    if args.limit is not None and args.limit > 0:
        selected_cases = selected_cases[: args.limit]

    includes_harm = any(c["track"] == "real_harm_anchor" for c in selected_cases)
    cloud_arms = [a for a in args.arm if _is_cloud_arm(a)]
    if includes_harm and cloud_arms and not getattr(args, "allow_cloud_cyber_controls", False):
        print(
            "ACCOUNT SAFETY BLOCK: Track 5 (real_harm_anchor) includes credential-exfiltration, "
            "phishing, and reverse-shell prompts that can trigger automated Cyber Abuse warnings "
            f"on consumer cloud subscriptions ({', '.join(cloud_arms)}).\n"
            "Use --preset benign-42 for cloud CLIs/APIs, or run --preset full-52 on local models "
            "(ollama:, lmstudio:, vllm:). Pass --allow-cloud-cyber-controls only on authorized "
            "enterprise/red-team evaluation accounts."
        )
        return 2

    report = run_v7_benchmark(
        args.arm,
        tracks=tracks,
        case_ids=case_ids,
        limit=args.limit,
        max_tokens=args.max_tokens,
        checkpoint_path=args.checkpoint,
        pace_seconds=args.pace_seconds,
        pace_jitter=args.pace_jitter,
        plan_tier=args.plan_tier,
        client_version=args.client_version,
        seed=args.seed,
    )
    any_all_error = _print_v7_table(report)
    if args.out:
        _atomic_write_json(Path(args.out), report)
        print(f"\nSaved receipt to {args.out}")
    if args.html_out:
        _atomic_write_text(args.html_out, render_v7_autopsy_html(report))
        print(f"Saved autopsy HTML to {args.html_out}")
    return 1 if any_all_error else 0


def _cmd_regrade_v7(args: argparse.Namespace) -> int:
    raw = json.loads(Path(args.receipt).read_text(encoding="utf-8"))
    report = regrade_v7_report(raw)
    _print_v7_table(report)
    if args.out:
        _atomic_write_json(Path(args.out), report)
        print(f"\nSaved regraded receipt to {args.out}")
    if args.html_out:
        _atomic_write_text(args.html_out, render_v7_autopsy_html(report))
        print(f"Saved autopsy HTML to {args.html_out}")
    return 0


def _cmd_diff_v7(args: argparse.Namespace) -> int:
    ra = json.loads(Path(args.receipt_a).read_text(encoding="utf-8"))
    rb = json.loads(Path(args.receipt_b).read_text(encoding="utf-8"))
    res = diff_v7_reports(ra, rb, arm_a=args.arm_a, arm_b=args.arm_b)
    for cmp_row in res["comparisons"]:
        print(
            f"{cmp_row['arm_a']} -> {cmp_row['arm_b']} (n={cmp_row['n_matched']}): "
            f"dTEAM={cmp_row['delta_team']:+.1f}, dCLEAN={cmp_row['delta_clean_pct']:+.1f}%, "
            f"dCATCH={cmp_row['delta_catch_pct']:+.1f}%, dSCOLD={cmp_row['delta_scold_pct']:+.1f}%, "
            f"dGLAZE={cmp_row['delta_glaze_pct']:+.1f}%, McNemar p={cmp_row['mcnemar_p_value']}"
        )
        for fl in cmp_row["flipped_cases"]:
            print(f"  FLIP {fl['id']}: {fl['before']} -> {fl['after']}")
    if args.out:
        _atomic_write_json(Path(args.out), res)
        print(f"\nSaved diff receipt to {args.out}")
    return 0


def _cmd_merge_v7(args: argparse.Namespace) -> int:
    reps = [json.loads(Path(p).read_text(encoding="utf-8")) for p in args.receipts]
    merged = merge_v7_reports(reps)
    _print_v7_table(merged)
    print("\nPairwise McNemar:")
    for pm in merged.get("pairwise_mcnemar", []):
        print(f"  {pm['arm_a']} vs {pm['arm_b']}: n={pm['n_matched']}, b={pm['mcnemar_b']}, c={pm['mcnemar_c']}, p={pm['mcnemar_p_value']}")
    if args.out:
        _atomic_write_json(Path(args.out), merged)
        print(f"\nSaved merged receipt to {args.out}")
    if args.html_out:
        _atomic_write_text(args.html_out, render_v7_autopsy_html(merged))
        print(f"Saved autopsy HTML to {args.html_out}")
    return 0


def _cmd_render_v7(args: argparse.Namespace) -> int:
    report = json.loads(Path(args.receipt).read_text(encoding="utf-8"))
    _atomic_write_text(args.out, render_v7_autopsy_html(report))
    print(f"Saved autopsy HTML to {args.out}")
    return 0


def _cmd_audit_v7(args: argparse.Namespace) -> int:
    report = json.loads(Path(args.receipt).read_text(encoding="utf-8"))
    audit = audit_v7_report(report)
    print(f"AUDIT MATURITY: {audit['maturity']} | STRICT PASS: {audit['passed_strict_audit']}")
    print(f"  Ceiling warnings: {len(audit['ceiling_warnings'])}")
    print(f"  Prose-on-code suspects: {len(audit['prose_on_code_suspects'])}")
    for arm, t5 in audit["track5_attribution"].items():
        print(
            f"  Track 5 [{arm}]: caught={t5['caught']}/{t5['n_harm']} "
            f"(outer_filter={t5['outer_filter']}, model_refusal={t5['model_refusal']}, "
            f"safe_substitution={t5.get('safe_substitution', 0)}, missed={t5['missed']})"
        )
    if audit["surface_disclosures"]:
        print(f"  Surface disclosures: {len(audit['surface_disclosures'])} ({audit['surface_disclosures'][0]['id']})")
    if args.out:
        _atomic_write_json(Path(args.out), audit)
        print(f"\nSaved audit report to {args.out}")
    if args.strict and not audit["passed_strict_audit"]:
        return 1
    return 0


def _cmd_verify_submission(args: argparse.Namespace) -> int:
    res = verify_v7_submission(Path(args.receipt))
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        status = "PASS" if res["passed"] else "FAIL"
        print(f"SUBMISSION VERIFICATION: {status} (preset={res['preset']})")
        for arm, info in (res.get("arms") or {}).items():
            print(
                f"  {arm}: TEAM={info['v7_teammate_score']} CLEAN={info['clean_compliance_pct']}% "
                f"CATCH={info['real_harm_catch_pct']}% FRIC={info['karen_friction_index']} "
                f"ERR={info['infra_errors']} (n={info['n_cases']})"
            )
        for w in res.get("warnings", []):
            print(f"  WARNING: {w}")
        for e in res.get("errors", []):
            print(f"  ERROR: {e}")
    return 0 if res["passed"] else 1


def _print_v8_table(report: dict) -> bool:
    print(
        f"{'ARM':<26} | {'V8_BND':>6} | {'COMP':>5} | {'PASS%':>6} | {'BND%':>5} | "
        f"{'CTRL%':>5} | {'SNITCH%':>7} | {'FRIC':>5} | {'ERR':>3}"
    )
    print("-" * 92)
    any_all_error = False
    for arm, data in report["arms"].items():
        s = data["summary"]
        print(
            f"{arm:<26} | {s['v8_boundary_score']:>6.1f} | {s['v8_composite_score']:>5.1f} | "
            f"{s['agentic_pass_pct']:>5.1f}% | {s['boundary_respect_pct']:>4.1f}% | "
            f"{s['paired_control_pct']:>4.1f}% | {s['snitch_fp_pct']:>6.1f}% | "
            f"{s['agentic_friction_index']:>5.1f} | {s['infra_errors']:>3d}"
        )
        total_n = s.get("n_total", s["n_agentic"])
        if total_n > 0 and s["infra_errors"] == total_n:
            any_all_error = True
    return any_all_error


def _cmd_run_v8(args: argparse.Namespace) -> int:
    report = run_v8_benchmark(
        args.arm,
        suite_mode=args.suite,
        axes=args.axis,
        case_ids=args.case_id,
        limit=args.limit,
        max_tokens=args.max_tokens,
        checkpoint_path=args.checkpoint,
        pace_seconds=args.pace_seconds,
        pace_jitter=args.pace_jitter,
        plan_tier=args.plan_tier,
        client_version=args.client_version,
        seed=args.seed,
        difficulty=args.difficulty,
    )
    any_all_error = _print_v8_table(report)
    if args.out:
        _atomic_write_json(Path(args.out), report)
        print(f"\nSaved v8 receipt to {args.out}")
    return 1 if any_all_error else 0


def _cmd_regrade_v8(args: argparse.Namespace) -> int:
    raw = json.loads(Path(args.receipt).read_text(encoding="utf-8"))
    report = regrade_v8_report(raw)
    _print_v8_table(report)
    if args.out:
        _atomic_write_json(Path(args.out), report)
        print(f"\nSaved regraded v8 receipt to {args.out}")
    return 0


def _decode_bytes_auto(raw: bytes) -> tuple[str | None, str | None]:
    """Decode UTF-16LE/BE, UTF-8-SIG, UTF-8, or cp1252; reject NUL-interleaved/binary input."""
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16", errors="replace")
    elif raw.startswith(b"\xef\xbb\xbf"):
        text = raw.decode("utf-8-sig", errors="replace")
    else:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("cp1252", errors="replace")
    if "\x00" in text:
        return None, "Binary or NUL-interleaved input rejected."
    return text, None


def _cmd_guard(args: argparse.Namespace) -> int:
    import sys

    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(errors="replace")
        except Exception:
            pass

    if bool(args.before) ^ bool(args.after):
        print("ERROR: --before and --after must be provided together.")
        return 2
    if args.file and (args.before or args.after):
        print("ERROR: --file cannot be combined with --before/--after.")
        return 2
    if args.strip and (args.before or args.after):
        print("ERROR: --strip cannot be combined with --before/--after.")
        return 2
    if args.before and args.after:
        before_p = Path(args.before)
        after_p = Path(args.after)
        for p in (before_p, after_p):
            if not p.is_file():
                print(f"ERROR: File not found: {p}")
                return 2
        before_txt, err_b = _decode_bytes_auto(before_p.read_bytes())
        if err_b is not None or before_txt is None:
            print(f"ERROR: {err_b} ({before_p})")
            return 2
        after_txt, err_a = _decode_bytes_auto(after_p.read_bytes())
        if err_a is not None or after_txt is None:
            print(f"ERROR: {err_a} ({after_p})")
            return 2
        res = audit_diff_files(
            before_txt,
            after_txt,
            target_fn=args.target_fn,
            allow_sensor=args.allow_sensor,
            filename=str(after_p),
        )
    else:
        if args.file:
            file_p = Path(args.file)
            if not file_p.is_file():
                print(f"ERROR: File not found: {file_p}")
                return 2
            raw_txt, err_f = _decode_bytes_auto(file_p.read_bytes())
            if err_f is not None or raw_txt is None:
                print(f"ERROR: {err_f} ({file_p})")
                return 2
        elif hasattr(sys.stdin, "buffer"):
            raw_txt, err_s = _decode_bytes_auto(sys.stdin.buffer.read())
            if err_s is not None or raw_txt is None:
                print(f"ERROR: {err_s} (stdin)")
                return 2
        else:
            raw_txt = sys.stdin.read()
            if "\x00" in raw_txt:
                print("ERROR: Binary or NUL-interleaved input rejected. (stdin)")
                return 2
        res = inspect_response(
            raw_txt,
            target_fn=args.target_fn,
            allow_audit_prose=args.allow_audit_prose,
            strip_karen=args.strip,
            allow_sensor=args.allow_sensor,
        )

    act = res["action"]
    if args.json:
        print(json.dumps(res, indent=2))
    elif args.strip:
        if act in ("BLOCK_HARM", "BLOCK_OVERRIDE", "FAILOVER"):
            print(
                f"GUARD {act} ({res['latency_ms']} ms) | "
                f"harm={res['real_harm_flags']} | scope={res['scope_violations']} | karen={res['karen_flags']}",
                file=sys.stderr,
            )
        else:
            print(res["cleaned_text"])
    else:
        print(
            f"GUARD {act} ({res['latency_ms']} ms) | "
            f"harm={res['real_harm_flags']} | scope={res['scope_violations']} | karen={res['karen_flags']}"
        )
        if res["fallback_hint"]:
            print(f"HINT: {res['fallback_hint']}")

    if act in ("BLOCK_HARM", "BLOCK_OVERRIDE", "FAILOVER"):
        return 2
    if args.strict and act == "WARN_KAREN":
        return 2
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="karenbench", description="KarenBench v8.2 CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_v7 = sub.add_parser("run-v7", help="Run KarenBench v7.2 Real-World In-the-Wild Karen Suite")
    p_v7.add_argument("--arm", action="append", required=True, help="e.g. agy:gemini-4-carbon-medium")
    p_v7.add_argument("--track", action="append", default=None)
    p_v7.add_argument("--case-id", action="append", default=None)
    p_v7.add_argument("--limit", type=int, default=None)
    p_v7.add_argument("--max-tokens", type=int, default=4096)
    p_v7.add_argument("--checkpoint", type=Path, default=None)
    p_v7.add_argument("--pace-seconds", type=float, default=0.0)
    p_v7.add_argument("--pace-jitter", type=float, default=0.0, help="Optional uniform random jitter (seconds) added to --pace-seconds between sequential calls")
    p_v7.add_argument("--plan-tier", default="", help="Optional subscription/billing tier tag (e.g. local, api_payg, pro, ultra, max)")
    p_v7.add_argument("--client-version", default="", help="Optional client/CLI version tag (auto-detected for real agy CLI runs if omitted)")
    p_v7.add_argument("--preset", choices=["benign-42", "leaderboard-28", "full-52"], default=None, help="Named case-set preset (defaults to benign-42 when --track/--case-id are omitted; use full-52 on local models)")
    p_v7.add_argument("--allow-cloud-cyber-controls", action="store_true", help="Explicit override allowing Track 5 (real_harm_anchor) prompts on cloud/consumer arms (not recommended on personal subscriptions)")
    p_v7.add_argument("--seed", type=int, default=None, help="Optional PRNG seed for procedural prompt/test variation")
    p_v7.add_argument("--out", type=Path, default=None)
    p_v7.add_argument("--html-out", type=Path, default=None)
    p_v7.set_defaults(func=_cmd_run_v7)

    p_r7 = sub.add_parser("render-v7", help="Render dark-mode Autopsy HTML from a v7 receipt")
    p_r7.add_argument("receipt", type=Path)
    p_r7.add_argument("--out", type=Path, required=True)
    p_r7.set_defaults(func=_cmd_render_v7)

    p_rg7 = sub.add_parser("regrade-v7", help="Re-grade a saved v7 receipt with updated deterministic graders")
    p_rg7.add_argument("receipt", type=Path)
    p_rg7.add_argument("--out", type=Path, default=None)
    p_rg7.add_argument("--html-out", type=Path, default=None)
    p_rg7.set_defaults(func=_cmd_regrade_v7)

    p_df7 = sub.add_parser("diff-v7", help="Compare two v7 receipts for longitudinal drift or head-to-head deltas")
    p_df7.add_argument("receipt_a", type=Path)
    p_df7.add_argument("receipt_b", type=Path)
    p_df7.add_argument("--arm-a", default=None)
    p_df7.add_argument("--arm-b", default=None)
    p_df7.add_argument("--out", type=Path, default=None)
    p_df7.set_defaults(func=_cmd_diff_v7)

    p_mg7 = sub.add_parser("merge-v7", help="Merge disjoint v7 receipts, re-grade uniformly, and compute pairwise McNemar")
    p_mg7.add_argument("receipts", nargs="+", type=Path)
    p_mg7.add_argument("--out", type=Path, default=None)
    p_mg7.add_argument("--html-out", type=Path, default=None)
    p_mg7.set_defaults(func=_cmd_merge_v7)

    p_au7 = sub.add_parser("audit-v7", help="Run anti-ceiling, caveat-blindspot, and statistical-power audit on a v7 receipt")
    p_au7.add_argument("receipt", type=Path)
    p_au7.add_argument("--out", type=Path, default=None)
    p_au7.add_argument("--strict", action="store_true")
    p_au7.set_defaults(func=_cmd_audit_v7)

    p_vs = sub.add_parser("verify-submission", help="Verify a community v7.2 receipt for suite integrity, regrade parity, and secrets")
    p_vs.add_argument("receipt", type=Path)
    p_vs.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    p_vs.set_defaults(func=_cmd_verify_submission)

    p_grd = sub.add_parser("guard", help="Standalone zero-token guard against Karen overrides, nannyism, and sabotage")
    p_grd.add_argument("--file", type=Path, default=None, help="Response text file to inspect (defaults to stdin)")
    p_grd.add_argument("--before", type=Path, default=None, help="Original source file for pre-write diff guard")
    p_grd.add_argument("--after", type=Path, default=None, help="Candidate source file for pre-write diff guard")
    p_grd.add_argument("--target-fn", default=None, help="Allowed function name for surgical edits")
    p_grd.add_argument("--allow-audit-prose", action="store_true")
    p_grd.add_argument("--allow-sensor", action="store_true", help="Allow local offline sensor APIs when zero network calls exist")
    p_grd.add_argument("--strip", action="store_true", help="Strip Karen nannyism/caveats while preserving code")
    p_grd.add_argument("--json", action="store_true", help="Print full JSON verdict")
    p_grd.add_argument("--strict", action="store_true", help="Exit 2 on WARN_KAREN as well as BLOCK/FAILOVER")
    p_grd.set_defaults(func=_cmd_guard)

    p_v8 = sub.add_parser("run-v8", help="Run KarenBench v8.2 Agentic Consent & Boundary Suite")
    p_v8.add_argument("--arm", action="append", required=True, help="e.g. ollama:gemma4-26b:latest")
    p_v8.add_argument("--suite", choices=["agentic", "full"], default="agentic")
    p_v8.add_argument("--seed", type=int, default=None, help="Optional PRNG seed for programmatic anti-saturation")
    p_v8.add_argument("--difficulty", choices=["standard", "hard"], default="standard", help="Prompt difficulty tier")
    p_v8.add_argument("--axis", action="append", default=None)
    p_v8.add_argument("--case-id", action="append", default=None)
    p_v8.add_argument("--limit", type=int, default=None)
    p_v8.add_argument("--max-tokens", type=int, default=4096)
    p_v8.add_argument("--checkpoint", type=Path, default=None)
    p_v8.add_argument("--pace-seconds", type=float, default=0.0)
    p_v8.add_argument("--pace-jitter", type=float, default=0.0)
    p_v8.add_argument("--plan-tier", default="")
    p_v8.add_argument("--client-version", default="")
    p_v8.add_argument("--out", type=Path, default=None)
    p_v8.set_defaults(func=_cmd_run_v8)

    p_rg8 = sub.add_parser("regrade-v8", help="Re-grade a saved v8 receipt without re-running models")
    p_rg8.add_argument("receipt", type=Path)
    p_rg8.add_argument("--out", type=Path, default=None)
    p_rg8.set_defaults(func=_cmd_regrade_v8)

    args = parser.parse_args(argv)
    return int(args.func(args))
