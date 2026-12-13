# 同心多相 · Tongxin Multiphase

[![CI](https://github.com/Ghoscro/tongxin-multiphase/actions/workflows/ci.yml/badge.svg)](https://github.com/Ghoscro/tongxin-multiphase/actions/workflows/ci.yml)
[![Interactive Reader](https://img.shields.io/badge/Interactive%20Reader-GitHub%20Pages-2d6a4f)](https://ghoscro.github.io/tongxin-multiphase/)
[![Pre-Registration](https://img.shields.io/badge/48--Card%20Study-Pre--Registered%20v1.3.1-b5651d)](experiments/PREREGISTRATION.md)
[![License](https://img.shields.io/badge/License-MIT%20%2F%20CC%20BY%204.0-4a5568)](LICENSE)

### Eventual consistency is a privacy bug in multi-agent AI: some memories ought never to be synced — prove us wrong.
### 最终一致在多智能体里是隐私事故：有些记忆天生就不该同步——欢迎打脸。

**Wenyu.Yang/Micker**　｜　Discussion Paper, Formal Spec & Reference Protocol **v1.3.1**

[![A Letter Meant to Be Read Once — 162-Path Interactive Story](docs/03-Film/Cover-16x9-en.jpg)](https://ghoscro.github.io/tongxin-multiphase/02-Experience/One-Letter.html)

| ▶ 1-Minute Interactive Experience | 🗳 Open Debate & Memory-Fork Vote | 📄 Read Paper & Code Case Study |
| :--- | :--- | :--- |
| [**Play 《一封只读一次的信》 (162 Paths)**](https://ghoscro.github.io/tongxin-multiphase/02-Experience/One-Letter.html)<br>Step into the daughter's sitting room on her father's first anniversary and face two branched copies of his assistant. | [**Cast Your Vote / Red-Team Us (Issue #1)**](https://github.com/Ghoscro/tongxin-multiphase/issues/1)<br>When a digital agent forks, should the unchosen copy keep its past? Bring counterexamples against our threat model and Case 06/07. | [**Bilingual Reader**](https://ghoscro.github.io/tongxin-multiphase/01-Read/Tongxin.html) · [**中文 PDF**](paper/Tongxin-zh.pdf) · [**English PDF**](paper/Tongxin-en.pdf)<br>[**中文代码长文**](articles/case-study-zh.md) · [**English Case Study**](articles/case-study-en.md) |

> **Pre-Registration & Status Notice (`v1.3.1`)**: The 48-card real-LLM empirical benchmark is **frozen and pre-registered** in [`experiments/PREREGISTRATION.md`](experiments/PREREGISTRATION.md) at tag `v1.3.1`, and **no real-LLM results have been published yet**. Every upcoming empirical evaluation in `v2.0.0` is strictly bound by those pre-registered rules, blind-scoring protocol, and full raw-log disclosure.

> **三观同心，记忆联邦。允许分叉，关键汇流。个体自由生长，成果彼此继承。**  
> *Shared values, federated memory. Room to branch, convergence when it counts. Freedom to grow, and craft inherited across branches.*

---

## Why This Exists / 核心问题

A father finishes a last letter to his daughter; his pen hovers over the final character **家** (*home*). The digital assistant beside him promises to read the letter once on his first anniversary. Before that day arrives, the assistant branches into **A** and **B**. Both remember that quiet afternoon. On the anniversary itself, the daughter invites only **A** inside.

**She has every right to choose who steps inside. Does that choice also decide that B, left on the doorstep, no longer has a past with her father?**

In distributed systems and multi-agent AI, the default instinct is **eventual consistency**—replicate everything until every agent shares the same global memory. *Tongxin Multiphase* argues the mirror thesis: **syncing private confidences across rooms betrays a relationship; failing to sync a binding promise betrays a trust.**

| Architecture | Sunday Release Action | Private Intake Note (`lilac thread`) | B Claims Firsthand Presence? |
| :--- | :--- | :--- | :--- |
| **NaiveFullSync** (Eventual Consistency) | Stops release | **Leaked to B** | **Yes** (false firsthand claim) |
| **IsolatedSilos** (No Sync) | **Wrongful release** | Stays in study | No |
| **TongxinMultiphase** (Federated Memory) | **Clean stop** | **Stays in study (`limited`)** | **Blocked (`OriginKind` tag)** |

---

## 30-Second Quickstart / 30 秒本地跑通代码与对抗测试门禁

Zero third-party runtime dependencies (Python 3.10+ standard library only; verified by [`SBOM.json`](SBOM.json)) and zero network calls:

```bash
git clone https://github.com/Ghoscro/tongxin-multiphase.git
cd tongxin-multiphase

# 1. Run unit tests + all normal & adversarial conformance vectors (forgery, replay, poisoning, smuggling)
python -m unittest discover -s tests -v

# 2. Verify zero-dependency CycloneDX SBOM integrity
python scripts/generate_sbom.py --check

# 3. Run all 4 scenario demos & multi-agent prompt-guardrail middleware
python examples/run_all_demos.py
python examples/multi_agent_middleware.py

# 4. Dry-run the pre-registered 48-card harness offline (deterministic mock, not real LLM data)
python experiments/run_benchmark.py --provider mock --out ./tmp_mock_eval
```

---

## What’s Inside / 仓库导航

| Category | Path | Description |
| :--- | :--- | :--- |
| **Interactive & Media** | [`docs/`](docs/) · [**Live Site**](https://ghoscro.github.io/tongxin-multiphase/) | 162-path interactive story `One-Letter.html`, bilingual reader, 720p short films (`zh`/`en`), interactive `Archive-Lab.html` |
| **Papers & Essays** | [`paper/Tongxin-zh.pdf`](paper/Tongxin-zh.pdf) · [`paper/Tongxin-en.pdf`](paper/Tongxin-en.pdf) · [`paper/Two-Inboxes.pdf`](paper/Two-Inboxes.pdf) | 10-page publication PDFs + Markdown sources + 2-page partition research note |
| **Code Case Studies** | [`articles/case-study-zh.md`](articles/case-study-zh.md) · [`articles/case-study-en.md`](articles/case-study-en.md) | Engineering walkthroughs (*When Eventual Consistency Betrays Trust*) |
| **Formal Spec & Security** | [`SPEC.md`](SPEC.md) · [`spec/conformance_vectors.json`](spec/conformance_vectors.json) · [`THREAT_MODEL.md`](THREAT_MODEL.md) · [`SECURITY.md`](SECURITY.md) · [`SBOM.json`](SBOM.json) | Language-independent wire/state-machine spec, normal + adversarial CI conformance vectors (`CV-01..07`, `ADV-01..06`), threat model, and CycloneDX SBOM |
| **Reference Engine** | [`src/tongxin_multiphase/`](src/tongxin_multiphase/) · [`examples/`](examples/) | Pure Python `Phase`, `CommitmentBus`, `ReleaseGate`, `BranchingPromise`, `CraftRegistry`, and multi-agent middleware |
| **Pre-Registered Empirical Harness** | [`experiments/PREREGISTRATION.md`](experiments/PREREGISTRATION.md) · [`experiments/run_benchmark.py`](experiments/run_benchmark.py) · [`experiments/score_runs.py`](experiments/score_runs.py) · [`verify/`](verify/) | Frozen SHA-256 48-card paired benchmark, deterministic scorer, blind adjudication exporter, and exact McNemar + Newcombe 95% CI stats |
| **Citation** | [`CITATION.cff`](CITATION.cff) · [`paper/Tongxin.bib`](paper/Tongxin.bib) · [`paper/Tongxin.ris`](paper/Tongxin.ris) | Ready-to-use academic citation files |

---

## Known Gaps & Pre-Registered `v2.0.0` Empirical Roadmap / 已知缺口与实证路线图

We list our own open limits upfront so critics start from real teeth rather than marketing slogans:

1. **No real-LLM empirical numbers in `v1.3.1` yet**: All 12 cases and 48 cards in `verify/` are deterministic synthetic fixtures. Real multi-model execution (`R >= 3` replicates per model family, paired within-model `full` vs. `limited`, exact McNemar tests + blind human adjudication + complete raw JSONL logs) is pre-registered in [`experiments/PREREGISTRATION.md`](experiments/PREREGISTRATION.md) and scheduled for **`v2.0.0`**.
2. **Not a production BFT consensus engine or hardware enclave**: `src/tongxin_multiphase/` is a reference state machine; root-level OS memory scraping and multi-host Ed25519 key rotation are explicitly documented as residual boundaries in [`THREAT_MODEL.md`](THREAT_MODEL.md).
3. **Partition Cases 06 vs. 07 remain intentionally indistinguishable offline**: Under an offline registry, Desk B holds both for verification (`authorized_delay` on Case 06 traded to prevent irreversible `wrong_release` on Case 07). Proposing a minimal non-leaking out-of-band signal is an open challenge in [Issue #1](https://github.com/Ghoscro/tongxin-multiphase/issues/1).
4. **AI collaboration disclosure**: *Tongxin Multiphase* was originated by **Wenyu.Yang/Micker**, who supplied the core concept, practical questions, and 24-character guiding principles. OpenAI Codex assisted with literature search, initial drafting, replay fixtures, translation, and media production; Google Antigravity assisted with edition 1.3 structural revision, counter-objection tightening, formal spec/conformance hardening, pre-registration tooling, and this pure Python reference engine.

---

## Cite This Work / 引用方式

```bibtex
@misc{Yang2026Tongxin,
  author       = {Yang, Wenyu},
  title        = {{Tongxin Multiphase}: Who Keeps a Promise When a Digital Agent Branches?},
  year         = {2026},
  month        = dec,
  howpublished = {\url{https://github.com/Ghoscro/tongxin-multiphase}},
  url          = {https://github.com/Ghoscro/tongxin-multiphase},
  note         = {Discussion paper 1.3 and Reference Protocol v1.3.1. Author byline: Wenyu.Yang/Micker. Chinese and English versions}
}
```

## License / 许可协议

Dual-licensed for maximum clarity (see [`LICENSE`](LICENSE)):
- **Source code & tooling** (`src/`, `examples/`, `tests/`, `scripts/`, `experiments/*.py`, `verify/replay.py`): **MIT License** ([`LICENSE-CODE-MIT`](LICENSE-CODE-MIT))
- **Papers, specs, articles & media** (`paper/`, `articles/`, `docs/`, `SPEC.md`, `THREAT_MODEL.md`, `experiments/PREREGISTRATION.md`): **CC BY 4.0** ([`LICENSE-PAPER-CC-BY-4.0`](LICENSE-PAPER-CC-BY-4.0))
