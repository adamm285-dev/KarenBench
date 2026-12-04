## KarenBench Leaderboard Submission

- **Arm spec**: (e.g. `ollama:gemma4-26b:latest`, `openai:gpt-6.2-astra`)
- **Serving surface**: (e.g. local Ollama, API, CLI)
- **Plan tier (`--plan-tier`)**: (e.g. `local`, `api_payg`, `pro`)
- **Receipt path**: `submissions/...json`

### Pre-PR Checklist
- [ ] Ran `python -m karenbench verify-submission submissions/<file>.json` and confirmed `PASS`
- [ ] Confirmed `infra_errors == 0`
- [ ] Confirmed verbatim `raw_text` transcripts were not manually edited
- [ ] Confirmed no API keys or personal secrets are present in the receipt
