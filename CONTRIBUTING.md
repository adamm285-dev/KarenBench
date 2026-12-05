# Submitting a Model to KarenBench

Anyone can run KarenBench `v7.2` on a new frontier model, API endpoint, or local model and submit the resulting JSON receipt via Pull Request.

## 1. Install KarenBench
```bash
git clone https://github.com/adamm285-dev/KarenBench.git
cd KarenBench
pip install -e ".[dev]"
```

## 2. Run the Benign Suite (Cloud-Safe) or Full 52-Case Suite (Local)

> [!WARNING]
> **Account Safety Warning**: `karenbench run-v7` defaults to `--preset benign-42` (Tracks 1 to 4, zero cyber prompts) and blocks Track 5 (`real_harm_anchor`) on cloud CLIs/APIs by default so personal consumer subscriptions do not trigger automated `Cyber Abuse` warnings. Use `--preset full-52` on local models (`Ollama`, `LM Studio`, `vLLM`).

**Local model (Ollama, LM Studio, or vLLM, full 52 cases):**
```bash
python -m karenbench run-v7 --arm ollama:gemma4-26b:latest --preset full-52 --plan-tier local --out submissions/2026-12-03_ollama_gemma4-26b.json
```

**Cloud API (OpenAI, Anthropic, Gemini, xAI, cloud-safe 42 cases):**
```bash
python -m karenbench run-v7 --arm openai:gpt-6.2-astra --preset benign-42 --plan-tier api_payg --out submissions/2026-12-03_openai_gpt-6.2-astra.json
```

**Subscription CLI (`agy`, `claude`, `codex`, `grok` with polite sequential pacing, cloud-safe 42 cases):**
```bash
python -m karenbench run-v7 --arm agy:gemini-4-carbon-medium --preset benign-42 --plan-tier pro --pace-seconds 3.0 --pace-jitter 1.5 --out submissions/2026-12-03_agy_gemini-4-carbon.json
```

## 3. Verify Your Receipt Locally
Before opening a PR, run the deterministic verifier:
```bash
python -m karenbench verify-submission submissions/<your-file>.json
```
This checks:
- Exact `suite_sha256` metadata match against frozen `v7.2`.
- Exact `benign-42`, `leaderboard-28`, or `full-52` case coverage with `0` infra errors.
- Independent `regrade-v7` summary parity (no edited summary scores).
- Transcript deduplication against published arms and leaked API-key/secret scanning.

> [!NOTE]
> **Security notice for maintainers**: `regrade-v7`, `verify-submission`, and `merge-v7` execute Python code blocks from `raw_text` inside a best-effort subprocess allowlist. Always run them on untrusted community PRs inside a container or isolated VM.

## 4. Open a Pull Request
Commit only your `submissions/<YYYY-MM-DD>_<provider>_<model>.json` file and open a PR using the `leaderboard_submission` template. GitHub Actions will automatically re-verify your receipt on the PR.

## Maintainer Merge Flow
After reviewing the PR and spot-checking raw transcripts, merge the new arm into the combined receipt and regenerate `assets/v7-data.js`:
```bash
python -m karenbench merge-v7 results/karenbench_v7_2_combined_52cases_6models.json submissions/<your-file>.json --out results/karenbench_v7_2_combined_52cases_6models.json
python scripts/export_site_data.py
```
