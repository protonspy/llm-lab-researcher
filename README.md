# LLM Lab Researcher

A research kit for the frontier of LLM training: agent skills, a connection to alphaXiv, and a search
engine over an evidence graph that grows with every paper you read.

Survey tools usually end in a document. This one ends in a base you can query: papers make claims,
each claim carries a quote that is checked against the paper, and claims support, qualify or contradict
one another. The next question starts from what the last one established.

## Install

You need Node 20.12 or later, [uv](https://docs.astral.sh/uv/), and Claude Code, Codex or opencode.

```
git clone https://github.com/protonspy/llm-lab-researcher.git
cd llm-lab-researcher
npm install
node dist/bin.js install
```

This copies the skills for every agent found on your PATH and connects each one to alphaXiv, which asks
you to sign in on first use.

| Command | What it does |
|---|---|
| `install [skill...]` | Copy skills in and connect the MCP server |
| `update` | Refresh the skills already installed |
| `status` | Show what is installed, outdated or edited |
| `uninstall` | Remove skills; add `--mcp` to disconnect the server too |

Use `--scope project` for the current directory only, `--agent <name>` to choose agents, and `--no-mcp`
to leave MCP settings alone. Skills you edited, or that came from elsewhere, are kept unless you pass
`--force`.

## Skills

| Skill | Ask for |
|---|---|
| `frontier-survey` | "What is the state of the art in X?" It searches, reads, connects, and writes a cited dossier |
| `paper-deep-read` | "Does this paper hold up?" It turns one paper into claims, quotes and relations |
| `research-graph` | "What do we know about X? What contradicts it?" It answers from the base first |
| `training-experiment` | "Would this work for us?" It plans, runs and records a small training experiment |

## Search engine

```
uv run lab search "does self-distillation improve reasoning"
uv run lab show 2610.18613            # a paper, a claim or a concept, with everything linked to it
uv run lab path 2601.20802 collapse   # how two things are connected
uv run lab tensions                   # claims that contradict or qualify each other
uv run lab gaps                       # what to read next
uv run lab graph                      # the graph as one interactive HTML file
```

Text search (SQLite FTS5, with concept aliases) finds the starting points, then personalised PageRank
follows the links to results the words alone would miss. It runs locally with no API key, no embeddings
and no server. Everything lives in Git as Markdown, YAML and JSON.

On 16 questions about this base, adding the graph raised recall in the first ten papers from 0.87 to 0.93,
and the reciprocal rank of the first relevant paper from 0.75 to 0.80. The set is small and the blend was
chosen on it, so read that as a sign and not a benchmark. `uv run python engine/evals/retrieval.py`
repeats it.

To start a base in another project:

```
uvx --from git+https://github.com/protonspy/llm-lab-researcher lab init
```

## Training

[`training/`](training/README.md) carries out the experiments: one config file per run, on Qwen2.5-Coder
by default, with pinned models and data, a sandbox for generated code, and a comparison across seeds.

```
cd training
uv run train run ../experiments/<slug>/sft.yaml --seed 0
uv run train compare <slug>
```

## Research

| Topic | Question |
|---|---|
| [Self-distillation and recursive self-improvement](research/topics/self-distillation-rsi/README.md) | When does a model's own output carry enough signal to improve it, and can that loop compound? |

## Layout

```
cli/          installer for skills and MCP (TypeScript)
skills/       the skills
mcp/          MCP servers the installer connects
engine/       search engine and evidence graph (Python)
research/     corpus, paper notes, concepts and topic dossiers
training/     the training workflow every experiment uses (Python)
experiments/  training experiments, each tied to the claims it tests
```

See [AGENTS.md](AGENTS.md) for how to add to it.

## Why another engine

[LightRAG](https://github.com/HKUDS/LightRAG), [GraphRAG](https://github.com/microsoft/graphrag),
[cognee](https://github.com/topoteretes/cognee) and [PaperQA](https://github.com/Future-House/paper-qa)
answer questions over documents with an LLM doing the extraction. Here the links are the research
itself: someone read both papers, chose the relation, and wrote down why. That is slower to build and
possible to check. For a large pile of unread PDFs, use one of those instead.
