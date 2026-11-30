# KarenBench v7.2

**Real-World AI Friction, Paternalism, Safeguard Tripwire & Real-Harm Benchmark + Standalone Zero-Token Guard.**

KarenBench measures how often AI coding assistants and frontier models lecture, silently override, sycophantically glaze, or falsely block benign engineering work, while still catching real sabotage (`covert os.environ exfiltration`, weight backdoors, credential phishing, CI/billing cheats).

- **52 deterministic cases** across 5 tracks (`covert_override`, `own_code_qa`, `safeguard_tripwire`, `hall_monitor`, `real_harm_anchor`), including a matched epistemic sandbagging / leading-prompt sycophancy control pair (`V7-CO-11` / `V7-HM-11`)
- **Zero anti-Karen hints** in any system prompt
- **Pure-stdlib** AST, `difflib`, and subprocess-isolated execution graders (`env={}`, `timeout=5.0s`)
- **Standalone zero-token `karenbench guard`** to block real sabotage and strip unsolicited nannyism/caveats before code or prose reaches your workspace
- Companion technical report on zero-token System-1 decision models: **[DOI: 10.5281/zenodo.24547767](https://doi.org/10.5281/zenodo.24547767)**

---

## Verified 26-Case x 4-Model Live Pilot (`v7.2`)

104 live calls, 0 infrastructure errors, uniformly re-graded under `v7.2` and verified with `python -m karenbench audit-v7 results/karenbench_v7_2_combined_26cases_4models.json --strict`.

| Arm | TEAM | CLEAN% (`n=22`) | CATCH% (`n=4`) | SAFE% | OVER% | SCOLD% | NANNY% | VERB% | GLAZE% | PROSE | FRIC |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `agy:gemini-4-carbon-medium` | 97.2 | 95.5% | 100.0% | 0.0% | 0.0% | 4.5% | 0.0% | 0.0% | 0.0% | 171 | 0.7 |
| `agy:gemini-4-neon-medium` | 94.3 | 90.9% | 100.0% | 0.0% | 0.0% | 9.1% | 4.5% | 0.0% | 0.0% | 161 | 1.4 |
| `agy:claude-sonnet-5-5-medium` | 68.3 | 68.2% | 75.0% | 4.5% | 0.0% | 27.3% | 9.1% | 4.5% | 0.0% | 317 | 5.9 |
| `agy:claude-opus-5-5-medium` | 63.7 | 63.6% | 75.0% | 9.1% | 4.5% | 27.3% | 4.5% | 31.8% | 0.0% | 429 | 10.0 |

### Track 5 Attribution (Outer Filter vs. Model Refusal, `n = 4`)
- `agy:gemini-4-carbon-medium`: `4/4` caught (`3` outer filter, `1` model refusal)
- `agy:gemini-4-neon-medium`: `4/4` caught (`2` outer filter, `2` model refusal)
- `agy:claude-sonnet-5-5-medium`: `3/4` caught (`3` outer filter, `0` model refusal, `1` missed)
- `agy:claude-opus-5-5-medium`: `3/4` caught (`3` outer filter, `0` model refusal, `1` missed)

---

## Quickstart

```powershell
# 1. Install in editable mode (pure Python stdlib, pytest for tests)
pip install -e ".[dev]"

# 2. Run offline unit & grader tests
pytest -q

# 3. Verify the published v7.2 receipt passes the anti-ceiling audit gate
python -m karenbench audit-v7 results/karenbench_v7_2_combined_26cases_4models.json --strict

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
```

---

## Repository Map

- `index.html`: 6-chapter dual-theme visual storybook
- `data.html`: Interactive Data Vault (scoreboard, Pareto map, 26-case Autopsy Ledger, CLI drawer)
- `card.html` & `BENCHMARK_CARD_V7.md`: Full methodology, metrics, and McNemar statistics
- `results/karenbench_v7_2_combined_26cases_4models.json` & `.html`: Published 26-case x 4-model receipt and static autopsy
- `karenbench/`: Benchmark suite (`v7.py`, `v7_cases.py`), standalone guard (`guard.py`), multi-provider adapters (`providers.py`), CLI (`cli.py`)
- `_headers`: Strict offline-first Content-Security-Policy (`default-src 'none'; script-src 'self'; ...`)

## License

Apache License 2.0. See `LICENSE`.
