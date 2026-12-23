---
name: frontier-survey
description: Survey the research frontier on an LLM or AI training topic and record it as a cited, checkable dossier in the research base. Use it whenever the user asks what the state of the art is, wants a literature review, a comparison of training methods, or an overview of a line of work (self-distillation, RL post-training, continual learning, recursive self-improvement, data curation, scaling), and when they ask to refresh or extend a topic that already exists. Use it even if they only say "research X" or "what is new in X".
compatibility: Needs the alphaXiv MCP server, uv, and a research base (research/corpus.json).
---

# Frontier survey

The product is a dossier at `research/topics/<slug>/README.md` in which every factual sentence can be
traced to a claim, and every claim to a quote in a paper. A survey that reads well but cannot be
checked is worth little at the frontier, where half the results are weeks old and many disagree.

Run the engine as `uv run lab` inside the llm-lab-researcher repository. In any other project, use
`uvx --from git+https://github.com/protonspy/llm-lab-researcher lab`, and run `lab init` once.

## 1. Look at what the base already knows

```
lab search "<topic>"        lab tensions --topic <slug>        lab gaps --topic <slug>
```

If the topic exists, you are refreshing it: read its README, then look only for work published after
its `updated` date and for papers that `gaps` lists. Do not start over.

## 2. Fix the question

Write one question the dossier will answer, and what is out of scope. "Self-distillation" is a
subject; "when does a model's own output carry enough signal to improve it?" is a question. The
question decides which papers matter, so settle it before searching.

Create the topic so papers can be filed under it:

```markdown
---
title: <title>
question: <the one question>
updated: <YYYY-MM-DD>
---
```

## 3. Discover

Use the alphaXiv tools. One search returns one neighbourhood, so vary the angle:

| Angle | Tool |
|---|---|
| What the field is doing now | `discover_papers`, default ranking |
| What it stands on | `discover_papers` with `prioritize: historical` |
| The last few weeks | `discover_papers` with `prioritize: recency` |
| Who disagrees | `discover_papers` asking for failures, limits, collapse, re-evaluations |
| A paper you can name | `lookup_paper`; never recall an arXiv id from memory |

The fourth row is the one that gets skipped. Positive results are over-represented in search
rankings, so go looking for the negative ones on purpose.

File what is relevant: `lab add <ids> --topic <slug>`. Then `lab gaps --topic <slug>` lists papers that
many of yours cite and you do not have. Those are usually the foundations a keyword search missed.
Papers that exist only on alphaXiv have no arXiv id and cannot join the corpus; if one matters, link
it in the dossier and say that it was not checked.

## 4. Choose what to read in full

Reading everything is not possible and reading only abstracts is how surveys go wrong. Pick 10 to 20
papers that change the answer to the question: the origin of each main idea, the strongest result for
each side, and every serious re-evaluation. Votes and views measure attention, not correctness.

Use the `paper-deep-read` skill for each. If you delegate to subagents, give each one 4 to 6 related
papers and the list of ids in the corpus, so they can record relations between papers.

## 5. Connect

Run `lab tensions --topic <slug>`. Two papers that contradict each other often measured different
things, so for each tension compare model size, benchmark, baseline tuning, training budget, and
whether the evaluation was held out. Record what you conclude as a relation in the note of the paper
that came later. Then run `lab gaps` again: a central claim that nobody else speaks to is a finding.

## 6. Write the dossier

```markdown
## Answer                what the evidence supports today, in one paragraph
## Map                   the main ideas and how they descend from each other
## What holds up         claims with support from more than one group
## What is disputed      each tension, and the most likely reason for it
## What nobody has shown open questions, phrased so an experiment could settle them
## Experiments worth running   small, ordered by information gained per GPU hour
## Method                search date, searches run, papers read in full and by abstract only
```

Cite as `[2601.20802#C1](../../papers/2601.20802.md)` for a claim and `[2601.20802](...)` for a paper.
`lab check` follows these links.

Keep three kinds of sentence apart, because readers act on them differently:

- **Reported**: the paper says it. Cite the claim, and give the number with its model and benchmark.
- **Replicated or disputed**: more than one group speaks to it. Cite all of them.
- **Our inference**: nobody said it. Write "we infer", and give the reason.

If a paper was read only as an abstract, say so where you cite it.

## 7. Check

`lab check` must report no problems and no quotes left without cached text. Then reread the Answer section
against the tensions list: if it would surprise someone who had read only the disputed claims, it is
overstated.
