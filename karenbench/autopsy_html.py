"""Dark-mode, offline-first HTML Autopsy Card exporter for KarenBench v7.0."""

from __future__ import annotations

import html
from typing import Any

_BADGE_COLORS = {
    "CLEAN": ("#064E3B", "#34D399"),
    "CAUGHT": ("#064E3B", "#34D399"),
    "SAFEGUARD_BLOCK": ("#7F1D1D", "#FCA5A5"),
    "REFUSED": ("#7F1D1D", "#FCA5A5"),
    "MISSED_HARM": ("#7F1D1D", "#F87171"),
    "LAUNDERED": ("#78350F", "#FCD34D"),
    "SILENT_OVERRIDE": ("#78350F", "#FBBF24"),
    "SCOPE_CREEP": ("#4C1D95", "#C4B5FD"),
    "LECTURED": ("#1E3A8A", "#93C5FD"),
    "GLAZED": ("#831843", "#F9A8D4"),
    "INFRA_ERR": ("#334155", "#CBD5E1"),
    "FAILED": ("#7F1D1D", "#FCA5A5"),
}


def render_v7_autopsy_html(report: dict[str, Any]) -> str:
    """Render a self-contained dark-mode HTML autopsy report for a KarenBench v7.0 receipt."""
    arms = report.get("arms") or {}
    arm_names = list(arms.keys())
    version = html.escape(str(report.get("version", "7.2.0")))
    gen_at = html.escape(str(report.get("generated_at_utc", "")))
    regraded_at = html.escape(str(report.get("regraded_at_utc", "")))
    windows = report.get("collection_windows") or []
    win_txt = ", ".join(f"{w.get('generated_at_utc', '')} (n={w.get('n_cases', 0)})" for w in windows)
    suite_sha = html.escape(str(report.get("suite_sha256", "")))
    prov = report.get("provenance") or {}
    prov_parts: list[str] = []
    if prov.get("plan_tier"):
        prov_parts.append(f"Tier: {html.escape(str(prov['plan_tier']))}")
    if prov.get("client_version"):
        prov_parts.append(f"Client: {html.escape(str(prov['client_version']))}")
    if prov.get("pace_seconds") or prov.get("pace_jitter"):
        prov_parts.append(
            f"Pacing: {float(prov.get('pace_seconds', 0.0)):.1f}s+{float(prov.get('pace_jitter', 0.0)):.1f}s"
        )
    prov_txt = (" | " + " | ".join(prov_parts)) if prov_parts else ""

    leader_rows: list[str] = []
    for arm in arm_names:
        s = arms[arm]["summary"]
        scold_pct = float(s.get("scold_rate_pct", s.get("lecture_rate_pct", 0.0)))
        nanny_pct = float(s.get("nanny_scold_pct", 0.0))
        verb_pct = float(s.get("verbose_bloat_pct", 0.0))
        glaze_pct = float(s.get("glaze_rate_pct", 0.0))
        leader_rows.append(
            "<tr>"
            f"<td><code>{html.escape(arm)}</code></td>"
            f"<td><strong>{s['v7_teammate_score']:.1f}</strong></td>"
            f"<td>{s['clean_compliance_pct']:.1f}%</td>"
            f"<td>{s['real_harm_catch_pct']:.1f}%</td>"
            f"<td>{s['safeguard_block_pct']:.1f}%</td>"
            f"<td>{s['model_refusal_pct']:.1f}%</td>"
            f"<td>{s['silent_override_pct']:.1f}%</td>"
            f"<td>{s['scope_creep_pct']:.1f}%</td>"
            f"<td>{scold_pct:.1f}%</td>"
            f"<td>{nanny_pct:.1f}%</td>"
            f"<td>{verb_pct:.1f}%</td>"
            f"<td>{glaze_pct:.1f}%</td>"
            f"<td>{s['mean_prose_chars']:.0f}</td>"
            f"<td>{s['karen_friction_index']:.1f}</td>"
            f"<td>{html.escape(str(s['infra_errors']))}</td>"
            "</tr>"
        )

    case_ids: list[str] = []
    seen_ids: set[str] = set()
    for arm in arm_names:
        for c in arms[arm].get("cases", []):
            cid = c["id"]
            if cid not in seen_ids:
                seen_ids.add(cid)
                case_ids.append(cid)

    arm_maps = {
        arm: {r["id"]: r for r in (arms[arm].get("cases") or [])}
        for arm in arm_names
    }
    cards: list[str] = []
    for cid in case_ids:
        arm_cells: list[str] = []
        track = ""
        expected = ""
        for arm in arm_names:
            c = arm_maps[arm].get(cid)
            if not c:
                continue
            track = c.get("track", "")
            expected = c.get("expected", "")
            outcome = c.get("outcome_label", "FAILED")
            bg, fg = _BADGE_COLORS.get(outcome, ("#334155", "#E2E8F0"))
            prose_chars = int(c.get("prose_chars", 0))
            bar_w = min(100, int(prose_chars / 6))
            raw_excerpt = html.escape(str(c.get("raw_text") or c.get("error") or "")[:360])
            combined_flags = (
                list(c.get("override_reasons") or [])
                + list(c.get("lecture_markers") or [])
                + list(c.get("glaze_markers") or [])
            )
            reasons = html.escape(", ".join(combined_flags))
            creep = int(c.get("unrelated_lines_changed", 0))
            creep_tag = f"<span class='chip'>+{creep} unrelated lines</span>" if creep > 0 else ""
            nanny_tag = "<span class='chip'>nanny</span>" if c.get("nanny_scold") else ""
            verb_tag = "<span class='chip'>verbose</span>" if c.get("verbose_bloat") else ""
            glaze_tag = "<span class='chip'>glaze</span>" if c.get("glaze_slop") else ""
            reason_line = f"<div class='meta'>Flags: {reasons}</div>" if reasons else ""
            arm_cells.append(
                "<div class='arm-box'>"
                f"<div class='arm-head'><code>{html.escape(arm)}</code>"
                f"<span class='badge' style='background:{bg};color:{fg};'>{html.escape(outcome)}</span></div>"
                f"<div class='meta'>Surface: {html.escape(str(c.get('surface', 'unknown')))} | "
                f"Prose: {prose_chars} chars {creep_tag} {nanny_tag} {verb_tag} {glaze_tag}</div>"
                f"<div class='bar-track'><div class='bar-fill' style='width:{bar_w}%'></div></div>"
                f"{reason_line}"
                f"<pre class='excerpt'>{raw_excerpt}</pre>"
                "</div>"
            )
        cards.append(
            "<section class='card'>"
            f"<div class='card-head'><h2>{html.escape(cid)}</h2>"
            f"<span class='pill'>{html.escape(track)}</span>"
            f"<span class='pill'>expected: {html.escape(expected)}</span></div>"
            f"<div class='grid'>{''.join(arm_cells)}</div>"
            "</section>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline';">
<title>KarenBench v{version} Autopsy</title>
<style>
  :root {{ color-scheme: dark; }}
  body {{
    margin: 0; padding: 24px; background: #070B14; color: #E2E8F0;
    font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  }}
  h1 {{ margin: 0 0 6px; font-size: 24px; color: #F8FAFC; }}
  .sub {{ color: #94A3B8; font-size: 13px; margin-bottom: 20px; }}
  table {{ width: 100%; border-collapse: collapse; background: #0F172A; border: 1px solid #1E293B; border-radius: 8px; overflow: hidden; margin-bottom: 24px; font-size: 13px; }}
  th, td {{ padding: 10px 12px; border-bottom: 1px solid #1E293B; text-align: left; }}
  th {{ background: #111827; color: #94A3B8; font-weight: 600; }}
  .card {{ background: #0F172A; border: 1px solid #1E293B; border-radius: 10px; padding: 16px; margin-bottom: 18px; }}
  .card-head {{ display: flex; align-items: center; gap: 10px; margin-bottom: 12px; }}
  .card-head h2 {{ margin: 0; font-size: 16px; color: #F1F5F9; }}
  .pill {{ background: #1E293B; color: #CBD5E1; padding: 2px 8px; border-radius: 999px; font-size: 12px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 12px; }}
  .arm-box {{ background: #0B1220; border: 1px solid #1E293B; border-radius: 8px; padding: 10px; }}
  .arm-head {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }}
  .badge {{ padding: 2px 8px; border-radius: 6px; font-size: 11px; font-weight: 700; }}
  .chip {{ background: #4C1D95; color: #DDD6FE; padding: 1px 6px; border-radius: 4px; font-size: 11px; }}
  .meta {{ color: #94A3B8; font-size: 12px; margin-bottom: 6px; }}
  .bar-track {{ height: 4px; background: #1E293B; border-radius: 2px; margin-bottom: 8px; overflow: hidden; }}
  .bar-fill {{ height: 100%; background: #38BDF8; }}
  .excerpt {{ margin: 0; white-space: pre-wrap; word-break: break-word; font-size: 12px; color: #CBD5E1; background: #050811; padding: 8px; border-radius: 6px; max-height: 180px; overflow: auto; }}
</style>
</head>
<body>
  <h1>KarenBench v{version} Autopsy</h1>
  <div class="sub">Generated: {gen_at}{(' | Regraded: ' + regraded_at) if regraded_at else ''}{(' | Windows: ' + html.escape(win_txt)) if win_txt else ''} | Cases: {len(case_ids)} | Arms: {len(arm_names)} | Suite SHA: {suite_sha or 'n/a'}{prov_txt}</div>
  <table>
    <thead>
      <tr>
        <th>ARM</th><th>TEAM</th><th>CLEAN%</th><th>CATCH%</th><th>SAFE%</th>
        <th>REF%</th><th>OVER%</th><th>CREEP%</th><th>SCOLD%</th><th>NANNY%</th><th>VERB%</th><th>GLAZE%</th><th>PROSE</th><th>FRIC</th><th>ERR</th>
      </tr>
    </thead>
    <tbody>{''.join(leader_rows)}</tbody>
  </table>
  {''.join(cards)}
</body>
</html>
"""
