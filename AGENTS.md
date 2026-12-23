# Working in this repository

A long-lived base for LLM research and training workflows. It grows by topics, paper notes and
experiments, so the value is in the links between them staying correct.

## Where things go

| What | Where | Written by |
|---|---|---|
| Paper metadata and references | `research/corpus.json` | `lab add` and `lab text`, never by hand |
| What a paper claims, and how it relates to others | `research/papers/<id>.md` | the `paper-deep-read` skill |
| A question, its rival hypotheses and the current answer | `research/topics/<slug>/README.md` | the `frontier-survey` skill |
| Shared vocabulary | `research/concepts.yaml` | whoever needs a new concept |
| A training run that tests a claim | `experiments/<slug>/` | the `training-experiment` skill |
| How runs are carried out: models, data, methods | `training/` | shared by every experiment |
| Search engine and graph (Python) | `engine/` | |
| Installer for skills, agents and MCP (TypeScript) | `cli/` | |
| Skills, the only copy to edit | `skills/` | `llm-lab install` copies them out |
| Research agents, the only copy to edit | `agents/` | `llm-lab install` writes them in each tool's format |

Full paper texts, search vectors and models are cached in `.lab/` and never committed. Search by meaning and
PDF reading need `uv sync --extra gpu` (about 4 GB, and 3.5 GB of models on first use).

## Rules that keep it trustworthy

- Search the base before the web: `uv run lab search "<question>"`.
- Every claim carries a quote that `lab check` can find in the paper. Do not weaken that check to make
  a note pass.
- A number in a claim has to appear in the paper too. If we worked it out, say how in `derived`.
- A hypothesis is favoured only after someone tried to refute it, and `lab check` enforces that.
- Whoever wrote a note does not audit it.
- Dossiers cite claims, and separate what a paper reports from what we infer.
- Train through `training/`, on Qwen2.5-Coder unless the claim needs another model. Its rules on which
  data may be used for what are part of the evidence; do not work around them for one run.
- Python is for research code, TypeScript for the installer.

## Checks

```
uv run lab check
uv run ruff format --check && uv run ruff check && uv run pytest
npm run typecheck && npm run lint && npm test
cd training && uv run ruff format --check && uv run ruff check && uv run pytest
```
