---
name: frontier-survey
description: Lead a research team through an LLM or AI training question, from rival hypotheses to a cited, checkable dossier in the research base. Use it whenever the user asks what the state of the art is, wants a literature review, a deep investigation, a comparison of training methods, a hypothesis checked against the literature, or an overview of a line of work (self-distillation, RL post-training, continual learning, recursive self-improvement, data curation, scaling), and when they ask to refresh or deepen a topic that already exists. Use it even if they only say "research X", "go deeper on X" or "what is new in X".
compatibility: Needs the alphaXiv MCP server, uv, and a research base (research/corpus.json). The research agents are optional.
---

# Frontier survey

You lead the investigation. The product is a dossier at `research/topics/<slug>/README.md` in which every
factual sentence can be traced to a claim, and every claim to a quote in a paper.

A shallow survey collects papers that agree with its first idea. A deep one sets up explanations that cannot
all be true, looks for the evidence that separates them, and lets someone attack the winner. That is the
difference this process exists to make, so spend the effort there and not on the number of papers.

Run the engine as `uv run lab` inside the llm-lab-researcher repository. In any other project, use
`uvx --from git+https://github.com/protonspy/llm-lab-researcher lab`, and run `lab init` once.

## The team

| Agent | Does | Why it is not you |
|---|---|---|
| `research-scout` | finds papers along one angle | separate branches do not inherit your first guess |
| `research-reader` | reads in full, writes notes | keeps whole papers out of your context |
| `research-auditor` | checks notes against the papers | whoever wrote a claim is the last to see its error |
| `research-linker` | relates claims across papers | needs both papers open, and patience |
| `research-challenger` | tries to refute one hypothesis | you will want your hypothesis to be true |

You keep the question, the hypotheses, the verdicts and the dossier, because they need the whole picture.

Match the team to the question. A narrow one needs one scout, a handful of papers and one challenge. A new topic
deserves three to five scouts and two or three readers. If the tool you run in has no subagents, take the
roles one after the other, and do the audit and the challenge from the paper's text and not from your notes.

A team pays when the reading is too much for one agent. For a narrow question, start with one agent told to keep going
until nothing new turns up: whether a team does better there is disputed, and it usually costs more.

Agents see only what you send. Give each one the question, the hypotheses, the ids it needs, and where to stop.
Never tell the auditor or the challenger which answer you expect.

## 1. Start from what the base knows

```
lab search "<topic>"      lab depth <slug>      lab tensions --topic <slug>
```

If the topic exists you are deepening it: `lab depth` lists what would change it most, and new work since its
`updated` date comes on top. Do not start over.

## 2. Fix the question

"Self-distillation" is a subject; "when does a model's own output carry enough signal to improve it?" is a
question. Ask what would be done differently depending on the answer. If nothing would, choose another one.

## 3. Write rival hypotheses

Do this before reading widely, while you can still be wrong cheaply. Two to five, in the topic's frontmatter:

```markdown
---
title: <title>
question: <the one question>
updated: <YYYY-MM-DD>
hypotheses:
  - id: H1
    says: Repeating the loop makes the model better at improving itself.
    rivals: [H2]                     # what else could explain the same results
    predicts: A student taught by the round 3 teacher beats one taught by the round 0 teacher, at equal compute.
    for: ["2603.19461#C1"]           # claims in the base
    against: ["2612.06167#C1"]
    challenged: 2026-12-23           # when someone last tried to refute it; leave out until then
    verdict: disputed                # open, untested, favoured, disputed, refuted
  - id: H2
    says: Later rounds only add training steps.
    ...
---
```

- Rivals must be able to explain the same results. "It works" against "it does not" teaches little; "it works by X"
  against "it works by Y" does. Always consider the dull one: more compute, a weak baseline, a leaked answer.
- `predicts` names something that would be seen if this one is true and its rival is not. If two hypotheses predict the
  same everywhere, they are one hypothesis.
- Leave room for none of them. In the one study that tested it, a model whose list lacked the right explanation settled
  on a wrong one half the time, and almost never when it could answer "none of these". After weighing, ask what the
  evidence would look like if every hypothesis here were false.
- `open` means not looked into yet. `untested` means you looked and nobody has measured it, which is a result.

## 4. Scout

Send scouts out at the same time, one angle each: origin, frontier, dissent, citations, elsewhere. Dissent is the
one that gets skipped, and search rankings favour positive results, so never skip it.

Compare what they bring before following any of it. File what is relevant yourself, in one command, because
parallel writers to the corpus would overwrite each other:

```
lab add <ids> --topic <slug>
lab text <ids>
lab passages "<what a hypothesis predicts>" --topic <slug>     # looks inside papers nobody has read yet
```

Papers that exist only on alphaXiv cannot join the corpus; link one in the dossier and say it was not checked.

## 5. Read what decides

Choose papers that separate the hypotheses: the origin of each idea, the strongest result on each side, every
serious re-evaluation, and what the others cite most. Votes and views measure attention, not correctness. Give each
reader one to five related papers. Add the concepts they ask for yourself.

Ask agents for facts with their quotes and conditions, not for opinions on the hypotheses. Passing facts on word for
word is what let a group use evidence that no single member held; debating it did not.

## 6. Audit, then link

Send every new note to an auditor that did not write it, and correct what it finds in the paper's own words. Then
the linker works through `lab pairs --topic <slug>`. In this order: a relation built on a wrong claim is worse than
none.

An exact quote is where checking starts. In one of our topics every quote was exact, and auditors still asked for
changes in about 40% of 281 claims, mostly because the claim reached further than the paper. Return each correction to
the reader who wrote the note, who may contest it from the text, and have the reworded claims audited once more.

Then have the linker's work audited against both papers. In the same topic 19 of 37 relations needed a correction, mostly
in the reason they gave.

## 7. Weigh

Put each claim under `for` or `against`, then set the verdict. Weigh and do not count: one careful comparison with a
tuned baseline and several seeds outweighs five papers without them, and papers that share authors, code or a
flawed benchmark are one source. When two results conflict, compare what was measured before choosing a side.
Often both hold under different conditions, and the condition is the real finding.

Say how certain each verdict is, and what lowers it: weak designs, results that disagree, a setting unlike ours, wide
intervals, few sources, or results that were probably never published. Models judge certainty badly: they miss
uncertainty and turn "some studies" into "consensus". So present the grade as a proposal, and ask the user to confirm it
where a decision depends on it.

## 8. Challenge

Give each hypothesis you are about to favour, or to build a conclusion on, to a challenger. One challenge is one draw,
and another run would raise other points. For the hypothesis the answer leans on most, send two who do not see each
other: one into the evidence it rests on, one outside the base. Answer the strongest attack by changing the verdict,
narrowing the hypothesis, or saying in the dossier why it fails. Then set `challenged`.

A hypothesis you had to reword is `open` again, because its new prediction has survived nothing yet. One written after the
reading explains what you had already seen, so say so in its text, and test it on papers found afterwards.

## 9. Go round again, or stop

Run `lab depth <slug>` and look at the first steps it lists. Go back to step 3 if the round produced a new
explanation, and to step 4 if a hypothesis is still open. Stop when a whole round changed no verdict, or when the
budget the user agreed to is spent, and say which of the two it was. A round usually costs less than the one before.

A hypothesis that ends `untested` becomes an experiment: hand it to the `training-experiment` skill, whose decision
rule is the prediction you already wrote.

## 10. Write the dossier

```markdown
## Answer                what the evidence supports today, in one paragraph
## Hypotheses            each with its verdict, what decided it, and the strongest attack it survived or not
## Map                   the main ideas and how they descend from each other
## What holds up         claims with support from more than one group
## What is disputed      each tension, and the most likely reason for it
## What nobody has shown open questions, phrased so an experiment could settle them
## Experiments worth running   small, ordered by information gained per GPU hour
## Method                rounds, searches run, who read what, what changed in each round, why it stopped
```

Cite as `[2601.20802#C1](../../papers/2601.20802.md)` for a claim and `[2601.20802](...)` for a paper.
`lab check` follows these links. Keep three kinds of sentence apart, because readers act on them differently:

- **Reported**: the paper says it. Cite the claim, and give the number with its model and benchmark.
- **Replicated or disputed**: more than one group speaks to it. Cite all of them.
- **Our inference**: nobody said it. Write "we infer", and give the reason.

If a paper was read only as an abstract, say so where you cite it.

## 11. Check

`lab check` must report no problems and no quotes left without cached text. Send the dossier to an auditor too: does
each sentence say what its claim says, and does each inference follow? You wrote it, so you will not see it. Then reread the Answer against the claims
listed under `against`: if it would surprise someone who had read only those, it is overstated.
