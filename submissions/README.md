# Community Leaderboard Submissions

This directory holds community-submitted KarenBench `v7.2` receipts verified via GitHub Actions (`verify-submission.yml`).

## Filename Convention
`<YYYY-MM-DD>_<provider>_<model>.json` (for example, `2026-12-03_ollama_gemma4-26b.json`).

## Trust Tiers
- **Maintainer Verified**: Runs executed and audited directly by the KarenBench maintainer.
- **Community Receipt (unauthenticated)**: Pull-request receipts whose `suite_sha256` metadata, deterministic `regrade-v7` summary parity, transcript dedup check, and secret scan passed CI, with raw transcripts submitted by a contributor.

See [CONTRIBUTING.md](../CONTRIBUTING.md) for the 1-line run and verification commands.
