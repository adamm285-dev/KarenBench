"""Build a clean static-site bundle for Cloudflare Workers Static Assets."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT_FILES = (
    "index.html",
    "data.html",
    "card.html",
    "BENCHMARK_CARD_V7.md",
    "robots.txt",
    "sitemap.xml",
    "feed.xml",
    "llms.txt",
    "_headers",
)

RESULT_FILES = (
    "results/karenbench_v7_2_combined_52cases_6models.json",
    "results/karenbench_v7_2_combined_52cases_6models.html",
)

FORBIDDEN_TOP_LEVEL = (
    "BENCHMARK_CARD_V8.md",
    "state.md",
    "decisions.md",
    ".git",
    "karenbench",
    "tests",
    "_local_archive",
)


def build_bundle(repo_root: Path, out_dir: Path) -> list[str]:
    """Copy only allowlisted public site files into out_dir and verify isolation."""
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    copied: list[str] = []

    for rel in ROOT_FILES:
        src = repo_root / rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing required site file: {src}")
        dst = out_dir / rel
        shutil.copy2(src, dst)
        copied.append(rel)

    assets_src = repo_root / "assets"
    assets_dst = out_dir / "assets"
    shutil.copytree(
        assets_src,
        assets_dst,
        ignore=shutil.ignore_patterns("__pycache__", ".DS_Store", "Thumbs.db"),
    )
    for p in sorted(assets_dst.rglob("*")):
        if p.is_file():
            copied.append(p.relative_to(out_dir).as_posix())

    for rel in RESULT_FILES:
        src = repo_root / rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing required result file: {src}")
        dst = out_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied.append(rel)

    for forbidden in FORBIDDEN_TOP_LEVEL:
        if (out_dir / forbidden).exists():
            raise AssertionError(f"Forbidden path leaked into bundle: {forbidden}")

    results_dir = out_dir / "results"
    if results_dir.exists():
        for p in results_dir.rglob("*"):
            if "v8" in p.name.lower():
                raise AssertionError(f"Forbidden v8 result leaked into bundle: {p.name}")

    return copied


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    out_dir = repo_root / "dist-site"
    copied = build_bundle(repo_root, out_dir)
    total_bytes = sum((out_dir / rel).stat().st_size for rel in copied)
    print(f"Built {out_dir} with {len(copied)} files ({total_bytes:,} bytes).")


if __name__ == "__main__":
    main()
