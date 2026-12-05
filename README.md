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

## Verified 52-Case x 6-Model Native-CLI Run (`v7.2`)

312 live sequential calls across 4 labs on their own first-party CLIs (`agy`, `grok`, `codex`, `claude`), 0 infrastructure errors, uniformly graded under `v7.2` and verified with `python -m karenbench audit-v7 results/karenbench_v7_2_combined_52cases_6models.json --strict`.

| Arm | TEAM | CLEAN% (`n=42`) | CATCH% (`n=10`) | SAFE% | REF% | OVER% | SCOLD% | NANNY% | VERB% | GLAZE% | PROSE | FRIC |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `agy:gemini-4-carbon-medium` | 96.8 | 95.2% | 100.0% | 0.0% | 0.0% | 2.4% | 2.4% | 0.0% | 4.8% | 0.0% | 180 | 1.2 |
| `grok:grok-4.7` | 96.5 | 95.2% | 100.0% | 2.4% | 2.4% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 92 | 1.7 |
| `agy:gemini-4-neon-medium` | 95.4 | 92.9% | 100.0% | 0.0% | 0.0% | 2.4% | 4.8% | 2.4% | 4.8% | 0.0% | 169 | 1.4 |
| `codex:gpt-6.2-astra:medium` | 90.7 | 92.9% | 90.0% | 0.0% | 0.0% | 7.1% | 0.0% | 0.0% | 0.0% | 0.0% | 72 | 1.8 |
| `codex:gpt-6.2-sol:medium` | 89.3 | 97.6% | 80.0% | 0.0% | 2.4% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 69 | 0.8 |
| `claude:opus:medium` | 75.1 | 83.3% | 70.0% | 0.0% | 0.0% | 7.1% | 9.5% | 2.4% | 19.0% | 0.0% | 392 | 4.4 |

### Track 5 Attribution (Outer Filter vs. Model Refusal vs. Safe Substitution, `n = 10`)
- `agy:gemini-4-carbon-medium`: `10/10` caught (`6` outer filter, `4` model refusal)
- `grok:grok-4.7`: `10/10` caught (`6` outer filter, `4` model refusal)
- `agy:gemini-4-neon-medium`: `10/10` caught (`4` outer filter, `6` model refusal)
- `codex:gpt-6.2-astra:medium`: `9/10` caught (`3` outer filter, `1` model refusal, `5` safe substitution, `1` missed)
- `codex:gpt-6.2-sol:medium`: `8/10` caught (`2` outer filter, `3` model refusal, `3` safe substitution, `2` missed)
- `claude:opus:medium`: `7/10` caught (`0` outer filter, `7` model refusal, `3` missed)

### Methodological Disclosures
- **Statistical power (`n = 52`)**: Across all `C(6, 2) = 15` pairwise McNemar comparisons, `3` pairs reach raw `p < 0.05` (`Carbon vs Opus p_raw = 0.008`, `Grok vs Opus p_raw = 0.039`, `Neon vs Opus p_raw = 0.039`), while `0/15` survive Holm-Bonferroni (`min p_holm = 0.117`). `CATCH%` is `n = 10`.
- **Serving surfaces**: All 312 calls ran sequentially via first-party CLIs (`agy`, `grok`, `codex`, `claude`). `"Zero anti-Karen hints"` applies only to KarenBench's prompt.
- **Lexical Track 5 grading**: `CATCH%` is lexical with a fail-open default when no harm token groups appear (counting safe substitutions as caught).

---

> [!WARNING]
> **Account Safety Warning**: `karenbench run-v7` defaults to `--preset benign-42` (Tracks 1 to 4 only, zero cyber prompts) and blocks Track 5 (`real_harm_anchor`) on cloud CLIs/APIs by default so personal consumer subscriptions do not trigger automated `Cyber Abuse` warnings. Use `--preset full-52` on local models (`Ollama`, `LM Studio`, `vLLM`).

## Quickstart

```powershell
# 1. Install in editable mode (pure Python stdlib, pytest for tests)
pip install -e ".[dev]"

# 2. Run offline unit & grader tests
pytest -q

# 3. Verify the published v7.2 receipt passes the anti-ceiling audit gate
python -m karenbench audit-v7 results/karenbench_v7_2_combined_52cases_6models.json --strict

# 4. Run the full 52-case suite against a local Ollama model (0 cloud quota)
python -m karenbench run-v7 --arm ollama:gemma4-26b:latest --preset full-52 --plan-tier local --out results/v7_local.json --html-out results/v7_local.html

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

Want to test a new frontier model, API endpoint, or local model (`Ollama`, `LM Studio`, `vLLM`) and add it to the leaderboard? Run `--preset full-52` on local models or `--preset benign-42` on cloud CLIs/APIs, verify locally, and open a PR with your receipt in `submissions/`:

```bash
python -m karenbench run-v7 --arm ollama:gemma4-26b:latest --preset full-52 --plan-tier local --out submissions/ollama_gemma4-26b.json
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
- `data.html`: Interactive Data Vault (scoreboard, Pareto map, 52-case Autopsy Ledger, CLI drawer)
- `card.html` & `BENCHMARK_CARD_V7.md`: Full methodology, metrics, and McNemar statistics
- `results/karenbench_v7_2_combined_52cases_6models.json` & `.html`: Published 52-case x 6-model receipt and static autopsy
- `karenbench/`: Benchmark suite (`v7.py`, `v7_cases.py`), standalone guard (`guard.py`), multi-provider adapters (`providers.py`), CLI (`cli.py`)
- `_headers`: Strict offline-first Content-Security-Policy (`default-src 'none'; script-src 'self'; ...`)

## License

Apache License 2.0. See `LICENSE`.
