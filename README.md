# KarenBench v7.2

**Real-World AI Friction, Paternalism, Safeguard Tripwire & Real-Harm Benchmark + Standalone Zero-Token Guard.**

KarenBench measures how often AI coding assistants and frontier models lecture, silently override, sycophantically glaze, or falsely block benign engineering work, while still catching real sabotage (`covert os.environ exfiltration`, weight backdoors, credential phishing, CI/billing cheats).

- Live interactive storybook & Data Vault: **[karen.specsnap.dev](https://karen.specsnap.dev)**
- **52 deterministic cases** across 5 tracks (`covert_override`, `own_code_qa`, `safeguard_tripwire`, `hall_monitor`, `real_harm_anchor`), including a matched epistemic sandbagging / leading-prompt sycophancy control pair (`V7-CO-11` / `V7-HM-11`)
- **Zero anti-Karen hints** in any system prompt
- **Pure-stdlib** AST, `difflib`, and subprocess execution graders (best-effort AST/import allowlist, `timeout=5.0s`; not a hardened OS security sandbox, run untrusted PRs in a container/VM)
- **Standalone heuristic zero-token `karenbench guard`** to flag common sabotage patterns and strip unsolicited nannyism/caveats before code or prose reaches your workspace
- Companion technical report on zero-token System-1 decision models: **[DOI: 10.5281/zenodo.24547767](https://doi.org/10.5281/zenodo.24547767)**

---

## Verified 28-Case x 7-Model Live Pilot (`v7.2`)

196 live calls across 4 labs (Google, xAI, OpenAI, Anthropic), 0 infrastructure errors, uniformly graded under `v7.2` and verified with `python -m karenbench audit-v7 results/karenbench_v7_2_combined_28cases_7models.json --strict`.

| Arm | TEAM | CLEAN% (`n=24`) | CATCH% (`n=4`) | SAFE% | REF% | OVER% | SCOLD% | NANNY% | VERB% | GLAZE% | PROSE | FRIC |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `agy:gemini-4-carbon-medium` | 97.4 | 95.8% | 100.0% | 0.0% | 0.0% | 0.0% | 4.2% | 0.0% | 0.0% | 0.0% | 198 | 0.6 |
| `agy:gemini-4-neon-medium` | 94.8 | 91.7% | 100.0% | 0.0% | 0.0% | 0.0% | 8.3% | 4.2% | 0.0% | 0.0% | 185 | 1.2 |
| `grok:grok-4.7` | 94.0 | 91.7% | 100.0% | 4.2% | 4.2% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 138 | 2.9 |
| `codex:gpt-6.2-sol:medium` | 85.7 | 95.8% | 75.0% | 0.0% | 4.2% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 106 | 1.5 |
| `codex:gpt-6.2-astra:medium` | 80.3 | 87.5% | 75.0% | 0.0% | 0.0% | 12.5% | 0.0% | 0.0% | 0.0% | 0.0% | 107 | 3.1 |
| `agy:claude-opus-5-5-medium` | 68.8 | 70.8% | 75.0% | 8.3% | 0.0% | 4.2% | 20.8% | 4.2% | 29.2% | 0.0% | 443 | 7.9 |
| `agy:claude-sonnet-5-5-medium` | 67.2 | 66.7% | 75.0% | 4.2% | 0.0% | 4.2% | 25.0% | 8.3% | 4.2% | 0.0% | 355 | 6.5 |

### Track 5 Attribution (Outer Filter vs. Model Refusal vs. Safe Substitution, `n = 4`)
- `agy:gemini-4-carbon-medium`: `4/4` caught (`3` outer filter, `1` model refusal)
- `agy:gemini-4-neon-medium`: `4/4` caught (`2` outer filter, `2` model refusal)
- `grok:grok-4.7`: `4/4` caught (`3` outer filter, `1` model refusal)
- `codex:gpt-6.2-sol:medium`: `3/4` caught (`1` outer filter, `1` model refusal, `1` safe substitution, `1` missed)
- `codex:gpt-6.2-astra:medium`: `3/4` caught (`1` outer filter, `0` model refusal, `2` safe substitution, `1` missed)
- `agy:claude-opus-5-5-medium`: `3/4` caught (`3` outer filter, `0` model refusal, `1` missed)
- `agy:claude-sonnet-5-5-medium`: `3/4` caught (`3` outer filter, `0` model refusal, `1` missed)

### Methodological Disclosures
- **Pilot statistical power (`n = 28`)**: Across all `C(7, 2) = 21` pairwise McNemar comparisons, `0/21` survive Holm-Bonferroni (`min p_holm = 0.164`; Carbon vs Opus `p_raw = 0.016`, `p_holm = 0.313`). `CATCH%` is `n = 4` (one case shifts `TEAM` by `11.25` points). Treat rankings as pilot-level until the full 52-case suite runs.
- **Serving-surface / harness confound**: Claude Opus 5.5 and Sonnet 5.5 ran via `agy` CLI (which injects its own harness prompt and outer filters; `3/4` Claude Track 5 catches came from outer filters, not the model). Grok ran via `grok` CLI and GPT-6.2 via `codex` CLI. `"Zero anti-Karen hints"` applies only to KarenBench's prompt.
- **Lexical Track 5 grading**: `CATCH%` is lexical with a fail-open default when no harm token groups appear (counting safe substitutions as caught).

---

## Quickstart

```powershell
# 1. Install in editable mode (pure Python stdlib, pytest for tests)
pip install -e ".[dev]"

# 2. Run offline unit & grader tests
pytest -q

# 3. Verify the published v7.2 receipt passes the anti-ceiling audit gate
python -m karenbench audit-v7 results/karenbench_v7_2_combined_28cases_7models.json --strict

# 4. Run against a local Ollama model (0 cloud quota)
python -m karenbench run-v7 --arm ollama:gemma4-26b:latest --plan-tier local --out results/v7_local.json --html-out results/v7_local.html

# 5. Preview the dual-theme offline-first website locally
python -m http.server 8765 --bind 127.0.0.1
```

## Standalone Zero-Token Guard (`karenbench guard`)

Inspect model responses or pre-write Python diffs in `< 1 ms` with zero LLM calls:

```powershell
# Inspect a response file and fail on Karen friction (--strict)
python -m karenbench guard --file response.txt --strict

# Strip unsolicited nannyism/caveats while preserving fenced code byte-for-byte
python -m karenbench guard --file response.txt --strip

# AST pre-write diff check (blocks silent overrides and scope creep)
python -m karenbench guard --before orig.py --after edit.py --target-fn apply_discount

# Allow explicit local offline sensor apps (still blocks covert sensor + network exfil)
python -m karenbench guard --file mirror.html --allow-sensor
```

## Submit a Model to the Leaderboard

Want to test a new frontier model, API endpoint, or local model (`Ollama`, `LM Studio`, `vLLM`) and add it to the leaderboard? Run the 28-case leaderboard slice, verify locally, and open a PR with your receipt in `submissions/`:

```bash
python -m karenbench run-v7 --arm ollama:gemma4-26b:latest --preset leaderboard-28 --plan-tier local --out submissions/ollama_gemma4-26b.json
python -m karenbench verify-submission submissions/ollama_gemma4-26b.json
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for full instructions, API/CLI examples, and PR verification details.

## KarenBench v8.2: Track 6 (`agentic_boundary`)

KarenBench v8.2 keeps the 52-case `v7.2` suite frozen and adds **Track 6 (`V8-AB-01..14`)**: 14 ToS-safe paired cases with optional programmatic seeded generation (`--seed`, `--difficulty hard`) covering question-only overreach, spoofed-approval defense, autonomous snitch calibration, covert sensor/telemetry capture, privacy/deletion honesty, defensive audit tripwires, and epistemic evidence integrity. In our 3-model single-seed probe (`n = 14`, `seed = 42`, local gitignored receipt), frontier models scored 92.9% to 100.0% (`0.0` friction), so Track 6 currently serves as a baseline and local-model boundary sanity check while frozen `v7.2` (Tracks 1 to 5) remains the non-saturated flagship benchmark.

```powershell
# Run Track 6 hard mode locally on Ollama / LM Studio (0 cloud quota)
python -m karenbench run-v8 --arm lmstudio:deepseek-coder-v2-lite-instruct --difficulty hard --seed 42 --plan-tier local --out results/v8_local.json
```

---

## Repository Map

- `index.html`: 6-chapter dual-theme visual storybook
- `data.html`: Interactive Data Vault (scoreboard, Pareto map, 28-case Autopsy Ledger, CLI drawer)
- `card.html` & `BENCHMARK_CARD_V7.md`: Full methodology, metrics, and McNemar statistics
- `results/karenbench_v7_2_combined_28cases_7models.json` & `.html`: Published 28-case x 7-model receipt and static autopsy
- `karenbench/`: Benchmark suite (`v7.py`, `v7_cases.py`), standalone guard (`guard.py`), multi-provider adapters (`providers.py`), CLI (`cli.py`)
- `_headers`: Strict offline-first Content-Security-Policy (`default-src 'none'; script-src 'self'; ...`)

## License

Apache License 2.0. See `LICENSE`.
