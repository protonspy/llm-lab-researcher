---
name: research-graph
description: Search the local research base and its evidence graph to answer a question from papers already read. Use it before searching the web or alphaXiv whenever the user asks what we know about a topic, how two papers or ideas relate, which results conflict, what is missing, what to read next, or wants to see the research graph, and before proposing any new experiment.
compatibility: Needs uv and a research base (research/corpus.json).
---

# Research graph

The base holds papers, the claims they make, the concepts they share, topics and experiments. Links
between them were written by someone who read both ends, and each carries its reason. Ask the base
first: an answer from it costs seconds and comes with evidence attached.

Run the engine as `uv run lab` inside the llm-lab-researcher repository, or as
`uvx --from git+https://github.com/protonspy/llm-lab-researcher lab` elsewhere.

| Question | Command |
|---|---|
| What do we know about this? | `lab search "<question>"` |
| Which specific results? | `lab search "<question>" --kind claim` |
| What is this, and what touches it? | `lab show <paper, claim or concept>` |
| What do the full texts say, read or not? | `lab passages "<question>" [--paper <id>]` |
| How are these two connected? | `lab path <a> <b>` |
| Where does the evidence conflict? | `lab tensions [--topic <slug>]` |
| What are we missing? | `lab gaps [--topic <slug>]` |
| How deep is this topic, and what next? | `lab depth <slug>` |
| Which claims should be compared? | `lab pairs [--topic <slug>]` |
| Let me look at it | `lab graph [--topic <slug>]` writes one HTML file |

Ids: a paper is `2601.20802`, a claim is `2601.20802#C1`, a concept is its key in `concepts.yaml`.

## Reading the results

A result marked `linked through X` did not match the words of the query. It came through the graph, so
read the link with `lab show X` before relying on it: it may be the opposing result you needed, or only
a neighbour.

Before you answer:

1. `lab show` the claims you will rely on, and look at what contradicts or qualifies them. Answering
   with a claim while its counter-evidence sits one link away is the main way to mislead here.
2. Say how well each paper was read. `read: abstract` means nobody has checked its tables.
3. Mark a relation whose basis is `inferred` as our reading, not as something the authors said.
4. Cite claim ids, so the user can follow them.
5. A passage is raw text that nobody has weighed. Read around it before using it, and prefer a claim when one exists.

Search reads for meaning when the `gpu` extra is installed (`uv sync --extra gpu` in the repository), so a
paraphrase or a question in another language works. The first search after new papers takes longer. `--quick`
matches words and links only and answers at once; it is also what you get without the extra, and then you have
to translate the question into English and use the words the authors would use.

There is always a best result, even when the base holds nothing on the subject. `weak match` at the top means
that is likely, but its absence proves nothing: read the result before you say the base covers something.

If the base does not cover the question, say so plainly, then offer the `frontier-survey` skill. Do not
fill the hole from memory without saying that is what you did.
