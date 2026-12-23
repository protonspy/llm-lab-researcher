# Working in this repository

A long-lived base for LLM research and training workflows. It grows by topics, paper notes and
experiments, so the value is in the links between them staying correct.

## Where things go

| What | Where | Written by |
|---|---|---|
| Paper metadata and references | `research/corpus.json` | `lab add`, never by hand |
| What a paper claims, and how it relates to others | `research/papers/<id>.md` | the `paper-deep-read` skill |
| A question and the current answer to it | `research/topics/<slug>/README.md` | the `frontier-survey` skill |
| Shared vocabulary | `research/concepts.yaml` | whoever needs a new concept |
| A training run that tests a claim | `experiments/<slug>/` | the `training-experiment` skill |
| How runs are carried out: models, data, methods | `training/` | shared by every experiment |
| Search engine and graph (Python) | `engine/` | |
| Installer for skills and MCP (TypeScript) | `cli/` | |
| Skills, the only copy to edit | `skills/` | `llm-lab install` copies them out |

Full paper texts are cached in `.lab/` and never committed.

## Rules that keep it trustworthy

- Search the base before the web: `uv run lab search "<question>"`.
- Every claim carries a quote that `lab check` can find in the paper. Do not weaken that check to make
  a note pass.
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
