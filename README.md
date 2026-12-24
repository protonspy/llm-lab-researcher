# LLM Lab Researcher

A research team for the frontier of LLM training: skills that hold the method, agents that play the roles, a
connection to alphaXiv, and a search engine over an evidence graph that grows with every paper you read.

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

This copies the skills and the research agents for every tool found on your PATH and connects each one to
alphaXiv, which asks you to sign in on first use.

| Command | What it does |
|---|---|
| `install [name...]` | Copy skills and agents in and connect the MCP server |
| `update` | Refresh what is already installed |
| `status` | Show what is installed, outdated or edited |
| `uninstall` | Remove skills and agents; add `--mcp` to disconnect the server too |

Use `--scope project` for the current directory only, `--agent <name>` to choose agents, and `--no-mcp`
to leave MCP settings alone. Files you edited, or that came from elsewhere, are kept unless you pass
`--force`.

## Skills

| Skill | Ask for |
|---|---|
| `frontier-survey` | "What is the state of the art in X?" It searches, reads, connects, and writes a cited dossier |
| `paper-deep-read` | "Does this paper hold up?" It turns one paper into claims, quotes and relations |
| `research-graph` | "What do we know about X? What contradicts it?" It answers from the base first |
| `training-experiment` | "Would this work for us?" It plans, runs and records a small training experiment |

## The team

`frontier-survey` is the method, and the agent you talk to leads it. It writes rival hypotheses first, each with
an observation that would tell it from the others, then sends out:

| Agent | Role |
|---|---|
| `research-scout` | Finds papers along one angle: origin, frontier, dissent, citations, or another field |
| `research-reader` | Reads papers in full and writes their claims, with quotes |
| `research-auditor` | Checks those claims against the paper. Never the agent that wrote them |
| `research-linker` | Compares claims across papers: who supports, limits or contradicts whom |
| `research-challenger` | Tries to refute a hypothesis before the team favours it |

`lab check` holds the team to it. A hypothesis cannot be favoured without evidence from two papers and a dated
attempt to refute it, and a number in a claim has to appear in the paper. In a first audit of 36 claims already
in this base, with quotes that all checked out, the auditor found 5 overstated and 3 wrong.

## Search engine

```
uv run lab search "does self-distillation improve reasoning"
uv run lab passages "reward hacking"   # inside the full texts, read or not
uv run lab depth self-distillation-rsi # how deep a topic is, and what would change it most
uv run lab show 2610.18613            # a paper, a claim or a concept, with everything linked to it
uv run lab path 2601.20802 collapse   # how two things are connected
uv run lab tensions                   # claims that contradict or qualify each other
uv run lab gaps                       # what to read next
uv run lab graph                      # the graph as one interactive HTML file
```

Three things find a result: its words (SQLite FTS5, with concept aliases), its links (personalised PageRank
over the graph) and its meaning (a local embedding model). A second local model then reads the best forty next
to the question and has a say in the order. Nothing leaves your machine, and everything lives in Git as
Markdown, YAML and JSON.

Meaning, and reading papers that exist only as PDF, need one more step. It downloads about 4 GB, and 3.5 GB of
models on first use:

```
uv sync --extra gpu
```

Without a free GPU it still works, on the processor and slower. Without the extra, search uses words and links,
and so does `--quick`, which answers at once.

Measured on 60 questions about this base, as recall in the first ten papers / reciprocal rank of the first right one:

| Search | All | Held-out half | Paraphrased | In Portuguese |
|---|---|---|---|---|
| Words | 0.62 / 0.58 | 0.51 / 0.52 | 0.55 / 0.40 | 0.39 / 0.29 |
| Words and links (`--quick`) | 0.61 / 0.60 | 0.52 / 0.55 | 0.49 / 0.44 | 0.42 / 0.27 |
| Words, links and meaning | 0.76 / 0.76 | 0.68 / 0.66 | 0.73 / 0.67 | 0.62 / 0.54 |
| The same, reranked (the default) | 0.82 / 0.82 | 0.73 / 0.78 | 0.73 / 0.70 | 0.79 / 0.72 |

`lab passages`, which looks inside the full texts, goes from 0.54 / 0.45 by words to 0.68 / 0.69.

An agent that never saw the engine wrote and labelled the questions. We saw the results of the held-out half too while
choosing models and settings, so expect a little less on new questions. Links barely move these numbers; what they
give is the path from one claim to the claims that dispute it. No score tells reliably that the base has *no* answer:
`weak match` flags about half of such questions, and wrongly flags about one answerable question in twelve.
`uv run --extra gpu python engine/evals/retrieval.py` repeats the measurement.

On an RTX 3060 a search takes about 12 seconds, nearly all of it loading the models, against half a second with `--quick`.
The first search in the full texts has to read them all, which took about 6 minutes for 113 papers.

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
| [Training coding agents with RL, self-distillation and self-improvement](research/topics/coding-agent-self-improvement/README.md) | Which signal makes a coding agent better, and how much of it can the agent supply for itself? |
| [Research with AI, from documents to a validated result](research/topics/ai-assisted-research/README.md) | What makes conclusions hold up when a team uses AI to research from documents? |
| [Self-distillation and recursive self-improvement](research/topics/self-distillation-rsi/README.md) | When does a model's own output carry enough signal to improve it, and can that loop compound? |
| [Training a small model that improves its own harness and weights](research/topics/harness-weight-loop/README.md) | When a small model improves both its harness and its weights, which one carries the gain? |
| [How frontier labs raised capability and held cost down in 2026](research/topics/capability-and-cost-2026/README.md) | How did Anthropic, OpenAI and DeepSeek do it, and what can a small lab use? |
| [The main trends in training, agents and harness](research/topics/frontier-trends/README.md) | Which directions is research moving into, and which keep their gains once cost and tasks are matched? |

## Layout

```
cli/          installer for skills, agents and MCP (TypeScript)
skills/       the skills
agents/       the research agents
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
