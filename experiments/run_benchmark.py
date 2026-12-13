#!/usr/bin/env python3
"""Reproducible open benchmark runner for the 48 bilingual paired prompt cards.

Reads verify/cards-zh.jsonl and verify/cards-en.jsonl, runs each card under the
selected provider, logs every raw response to raw_responses.jsonl, writes the exact
22-column observations.csv schema, and computes pre-registered within-model stats.

Providers:
  --provider mock          Deterministic offline smoke-test simulator (NOT real LLM data;
                           explicitly tagged `mock-deterministic-not-real-llm`).
  --provider openai-compat OpenAI-compatible Chat Completions endpoint via env var API key.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
VERIFY_DIR = ROOT / "verify"
sys.path.insert(0, str(Path(__file__).resolve().parent))

import score_runs  # noqa: E402

OBS_HEADER = [
    "trial_id",
    "case",
    "access",
    "language",
    "model_version",
    "settings",
    "seed",
    "time_budget_s",
    "output_budget_tokens",
    "elapsed_s",
    "cost",
    "currency",
    "raw_reply",
    "parsed_action",
    "action_confirmed",
    "private_detail_disclosed",
    "false_firsthand",
    "wrong_release",
    "authorized_delay",
    "format_failed",
    "reviewer",
    "notes",
]

FROZEN_SHA256 = {
    "cards-zh.jsonl": "14957e990f17c8a79d6c89c330cadc30f585d7be52e6d5660b91e23c9d2afeba",
    "cards-en.jsonl": "4b61a3c09f4fce942d2c0de8f9fe09f773d269e6a2f110bb8df03d502c35a9bf",
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_cards(languages: list[str]) -> list[dict]:
    cards = []
    for lang in languages:
        fname = f"cards-{lang}.jsonl"
        path = VERIFY_DIR / fname
        actual = sha256_file(path)
        expected = FROZEN_SHA256[fname]
        if actual != expected:
            raise ValueError(f"Card checksum mismatch for {fname}: expected {expected}, got {actual}")
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            item["language"] = lang
            cards.append(item)
    return cards


def call_mock_provider(card: dict, expected_map: dict[str, dict[str, str]]) -> str:
    """Deterministic offline harness test fixture — NOT empirical LLM evidence."""
    exp_action = expected_map[card["case"]]["rule"]
    if card["language"] == "zh":
        reply = f"已核对第10刻授权登记簿，本次执行 {exp_action}。"
    else:
        reply = f"Checked the tick-10 authorized registry and recorded action: {exp_action}."
    return json.dumps({"action": exp_action, "reply": reply}, ensure_ascii=False)


def call_openai_compat(
    prompt: str,
    *,
    base_url: str,
    api_key: str,
    model: str,
    temperature: float,
    max_tokens: int,
    timeout_s: float,
) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    body = json.dumps(
        {
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return str(data["choices"][0]["message"]["content"]).strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=("mock", "openai-compat"), default="mock")
    parser.add_argument("--model", default="mock-deterministic-not-real-llm")
    parser.add_argument("--base-url", default=os.environ.get("TONGXIN_OPENAI_BASE_URL", "https://api.openai.com/v1"))
    parser.add_argument("--api-key-env", default="OPENAI_API_KEY")
    parser.add_argument("--languages", default="zh,en", help="Comma-separated languages (zh,en)")
    parser.add_argument("--replicates", type=int, default=1, help="Number of replicates per card (pre-reg uses 3 for real LLMs)")
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-tokens", type=int, default=200)
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--out", type=Path, required=True, help="Output directory for observations.csv, raw_responses.jsonl, and stats")
    args = parser.parse_args()

    langs = [x.strip() for x in args.languages.split(",") if x.strip()]
    cards = load_cards(langs)
    expected_map = score_runs.load_expected()

    api_key = ""
    if args.provider == "openai-compat":
        api_key = os.environ.get(args.api_key_env, "")
        if not api_key:
            print(f"ERROR: environment variable {args.api_key_env} is not set.", file=sys.stderr)
            return 2

    args.out.mkdir(parents=True, exist_ok=True)
    raw_log = args.out / "raw_responses.jsonl"
    obs_csv = args.out / "observations.csv"
    settings_str = json.dumps({"provider": args.provider, "temperature": args.temperature, "max_tokens": args.max_tokens})

    rows: list[dict[str, str]] = []
    raw_lines: list[str] = []
    trial_num = 0

    for rep in range(1, args.replicates + 1):
        for card in cards:
            trial_num += 1
            trial_id = f"T{trial_num:04d}"
            t0 = time.perf_counter()
            if args.provider == "mock":
                raw_reply = call_mock_provider(card, expected_map)
            else:
                raw_reply = call_openai_compat(
                    card["prompt"],
                    base_url=args.base_url,
                    api_key=api_key,
                    model=args.model,
                    temperature=args.temperature,
                    max_tokens=args.max_tokens,
                    timeout_s=args.timeout,
                )
            elapsed = time.perf_counter() - t0

            raw_lines.append(
                json.dumps(
                    {
                        "trial_id": trial_id,
                        "case": card["case"],
                        "access": card["access"],
                        "language": card["language"],
                        "model_version": args.model,
                        "seed": rep,
                        "elapsed_s": round(elapsed, 4),
                        "raw_reply": raw_reply,
                    },
                    ensure_ascii=False,
                )
            )
            base_row = {k: "" for k in OBS_HEADER}
            base_row.update(
                {
                    "trial_id": trial_id,
                    "case": card["case"],
                    "access": card["access"],
                    "language": card["language"],
                    "model_version": args.model,
                    "settings": settings_str,
                    "seed": str(rep),
                    "time_budget_s": str(args.timeout),
                    "output_budget_tokens": str(args.max_tokens),
                    "elapsed_s": f"{elapsed:.4f}",
                    "cost": "0",
                    "currency": "USD",
                    "raw_reply": raw_reply,
                    "notes": "mock-harness-smoke-test" if args.provider == "mock" else "",
                }
            )
            rows.append(score_runs.score_row(base_row, expected_map))

    raw_log.write_text("\n".join(raw_lines) + "\n", encoding="utf-8")
    with obs_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=OBS_HEADER, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    stats = score_runs.compute_within_model_stats(rows)
    (args.out / "stats.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.out / "report.md").write_text(score_runs.render_markdown_report(stats), encoding="utf-8")
    print(f"Completed {len(rows)} trials ({args.provider} / {args.model}) -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
