#!/usr/bin/env python3
"""Deterministic CycloneDX 1.5 SBOM generator & drift checker for Tongxin Multiphase.

Usage:
  python scripts/generate_sbom.py            # write SBOM.json
  python scripts/generate_sbom.py --check    # fail with exit code 1 if SBOM.json is stale
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SBOM_PATH = ROOT / "SBOM.json"

INVENTORY_GLOBS = (
    "src/tongxin_multiphase/*.py",
    "examples/*.py",
    "experiments/*.py",
    "experiments/*.md",
    "experiments/results/v2.0.0/observations.csv",
    "experiments/results/v2.0.0/raw_responses.jsonl",
    "experiments/results/v2.0.0/EMPIRICAL_REPORT.md",
    "spec/*.json",
    "verify/replay.py",
    "verify/cases.json",
    "verify/cards-*.jsonl",
    "scripts/generate_sbom.py",
    "SPEC.md",
    "THREAT_MODEL.md",
    "SECURITY.md",
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_sbom() -> dict:
    files: list[Path] = []
    seen: set[Path] = set()
    for pattern in INVENTORY_GLOBS:
        for p in sorted(ROOT.glob(pattern)):
            if p.is_file() and p not in seen:
                seen.add(p)
                files.append(p)
    files.sort(key=lambda p: p.relative_to(ROOT).as_posix())

    components = [
        {
            "type": "platform",
            "bom-ref": "runtime:python-stdlib",
            "name": "python-standard-library",
            "version": ">=3.10",
            "description": "Zero third-party runtime dependencies; core protocol, verification replay, conformance tests, and benchmark scorer use Python standard library only.",
        }
    ]
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        components.append(
            {
                "type": "file",
                "bom-ref": f"file:{rel}",
                "name": rel,
                "hashes": [{"alg": "SHA-256", "content": sha256_file(path)}],
            }
        )

    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "component": {
                "type": "library",
                "bom-ref": "pkg:github/Ghoscro/tongxin-multiphase@2.0.0",
                "name": "tongxin-multiphase",
                "version": "2.0.0",
                "author": "Wenyu.Yang/Micker",
                "licenses": [
                    {"license": {"id": "MIT"}},
                    {"license": {"id": "CC-BY-4.0"}},
                ],
                "externalReferences": [
                    {"type": "vcs", "url": "https://github.com/Ghoscro/tongxin-multiphase"}
                ],
            }
        },
        "components": components,
        "dependencies": [
            {
                "ref": "pkg:github/Ghoscro/tongxin-multiphase@2.0.0",
                "dependsOn": ["runtime:python-stdlib"],
            }
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify SBOM.json matches current repository state.")
    args = parser.parse_args()

    rendered = json.dumps(build_sbom(), indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if not SBOM_PATH.is_file():
            print("ERROR: SBOM.json is missing. Run `python scripts/generate_sbom.py`.", file=sys.stderr)
            return 1
        current = SBOM_PATH.read_text(encoding="utf-8")
        if current != rendered:
            print("ERROR: SBOM.json is out of date. Run `python scripts/generate_sbom.py`.", file=sys.stderr)
            return 1
        print(f"OK: SBOM.json matches {len(json.loads(rendered)['components']) - 1} inventoried artifacts (0 third-party runtime deps).")
        return 0

    SBOM_PATH.write_text(rendered, encoding="utf-8")
    print(f"Wrote {SBOM_PATH.relative_to(ROOT)} ({len(json.loads(rendered)['components']) - 1} artifacts).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
