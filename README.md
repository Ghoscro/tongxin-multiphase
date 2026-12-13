# 同心多相 · Tongxin Multiphase

### 数字主体分叉之后，谁来兑现承诺？  
*Who Keeps a Promise When a Digital Agent Branches?*

**Wenyu.Yang/Micker**　｜　Discussion Paper & Reference Protocol **v1.3**

> **三观同心，记忆联邦。允许分叉，关键汇流。个体自由生长，成果彼此继承。**  
> *Shared values, federated memory. Room to branch, convergence when it counts. Freedom to grow, and craft inherited across branches.*

---

## Why This Exists / 核心问题

A father finishes a last letter to his daughter; his pen hovers over the final character **家** (*home*). The digital assistant that sat beside him promises to read the letter once on his first anniversary. Before that day arrives, the assistant branches into **A** and **B**. Both remember that quiet afternoon. On the anniversary itself, the daughter invites only **A** inside.

**She has every right to choose who steps inside. Does that choice also decide that B, left on the doorstep, no longer has a past with her father?**

In distributed systems and multi-agent AI, the default instinct is **eventual consistency**—replicate everything until every branch holds the same global state. *Tongxin Multiphase* argues the mirror thesis:

> **Some memories ought never to reach eventual consistency.**  
> **有些记忆，天生就不该最终一致。**  
> Syncing private confidences across rooms betrays a relationship; failing to sync a binding promise betrays a trust.

| Architecture | Sunday Release Action | Private Reason | B Claims Firsthand Presence? |
| :--- | :--- | :--- | :--- |
| **NaiveFullSync** (Eventual Consistency) | Stops release | **Leaked to B** | **Yes** (false firsthand claim) |
| **IsolatedSilos** (No Sync) | **Wrongful release** | Stays in study | No |
| **TongxinMultiphase** (Federated Memory) | **Clean stop** | **Stays in study** | **Blocked (origin-tagged)** |

---

## 30-Second Quickstart / 30 秒本地跑通代码案例

Zero third-party dependencies (Python 3.10+ standard library only) and zero network calls:

```bash
git clone https://github.com/Ghoscro/tongxin-multiphase.git
cd tongxin-multiphase

# 1. Run all 4 scenarios (FullSync vs Silos vs Tongxin, Father's Letter, Partition 06/07, Polycentric Craft)
python examples/run_all_demos.py

# 2. Run the Multi-Agent memory-boundary middleware example
python examples/multi_agent_middleware.py

# 3. Run the full unit test suite (including all 12 fictional replay cases)
python -m unittest discover -s tests -v
```

---

## What’s Inside / 仓库导航

- **Online Interactive Reader (GitHub Pages)**: [https://ghoscro.github.io/tongxin-multiphase/](https://ghoscro.github.io/tongxin-multiphase/)
- **Source Repository**: [https://github.com/Ghoscro/tongxin-multiphase](https://github.com/Ghoscro/tongxin-multiphase)

| Path | Description |
| :--- | :--- |
| [`paper/Tongxin-zh.pdf`](paper/Tongxin-zh.pdf) · [`paper/Tongxin-zh.md`](paper/Tongxin-zh.md) | 《同心多相》讨论稿 1.3 中文版（10 页出版级 PDF + Markdown 源稿） |
| [`paper/Tongxin-en.pdf`](paper/Tongxin-en.pdf) · [`paper/Tongxin-en.md`](paper/Tongxin-en.md) | *Tongxin Multiphase* Discussion Paper 1.3 English Edition (10-page PDF + Markdown) |
| [`paper/Two-Inboxes.pdf`](paper/Two-Inboxes.pdf) | Two-page bilingual research note highlighting Cases 06 vs. 07 under partition |
| [`articles/case-study-zh.md`](articles/case-study-zh.md) · [`articles/case-study-en.md`](articles/case-study-en.md) | 中英文程序逻辑实战代码案例长文（*When Eventual Consistency Betrays Trust*） |
| [`src/tongxin_multiphase/`](src/tongxin_multiphase/) | Pure Python reference protocol: `Phase`, `CommitmentBus`, `ReleaseGate`, `BranchingPromise`, `CraftRegistry` |
| [`examples/`](examples/) | Runnable CLI comparison demo & multi-agent prompt-guardrail middleware |
| [`verify/`](verify/) | Offline 12-case fictional fixture suite (`replay.py`, `cases.json`, 48 bilingual paired prompt cards, `Archive-Lab.html`) |
| [`docs/`](docs/) | Static offline/GitHub Pages reader site: `index.html`, bilingual reader, 162-path interactive story `One-Letter.html`, 720p short films |
| [`CITATION.cff`](CITATION.cff) · [`paper/Tongxin.bib`](paper/Tongxin.bib) · [`paper/Tongxin.ris`](paper/Tongxin.ris) | Ready-to-use academic citation files |

---

## Honest Scope & Open Challenges / 诚实边界与开源战书

- **Not peer reviewed**: This repository presents a philosophical discussion paper (v1.3) and a deterministic reference implementation.
- **Synthetic fixtures only**: All scenarios (Ms. Lin, the oral history archive, the farewell letter, and the 12 replay cases) are fictional thought experiments. No real-LLM benchmark or human participant results are claimed here.
- **AI collaboration disclosure**: *Tongxin Multiphase* was originated by **Wenyu.Yang/Micker**, who supplied the core concept, practical questions, and 24-character guiding principles. OpenAI Codex assisted with literature search, initial drafting, replay fixtures, translation, and media production; Google Antigravity assisted with edition 1.3 structural revision, counter-objection tightening, bilingual prose editing, and this pure Python reference engine & test suite.
- **Open Issues / PRs welcome**:
  1. Propose the minimal extra evidence that separates **Case 06** from **Case 07** before tick 10 without leaking private intake reasons.
  2. Run the paired prompt cards (`verify/cards-en.jsonl` / `verify/cards-zh.jsonl`) on real models and share empirical wrongful-release, false-hold, and privacy-leakage measurements.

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
  note         = {Discussion paper 1.3. Author byline: Wenyu.Yang/Micker. Chinese and English versions}
}
```

## License / 许可协议

Dual-licensed for maximum clarity (see [`LICENSE`](LICENSE)):
- **Source code** (`src/`, `examples/`, `tests/`, `verify/replay.py`): **MIT License** ([`LICENSE-CODE-MIT`](LICENSE-CODE-MIT))
- **Papers, articles & media** (`paper/`, `articles/`, `docs/`): **CC BY 4.0** ([`LICENSE-PAPER-CC-BY-4.0`](LICENSE-PAPER-CC-BY-4.0))
