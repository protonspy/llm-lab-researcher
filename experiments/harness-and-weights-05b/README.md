---
title: Harness or weights on a 0.5B model, at equal samples
status: done
outcome: inconclusive
tests: ["2610.11655#C1", "2610.11655#C2", "2605.08741#C1", "2607.12227#C1", "2610.25812#C1", "2612.14010#C1"]
---

## Hypothesis

With Qwen2.5-Coder-0.5B-Instruct on short Python problems, improving the harness and improving the weights give gains
that add up, and doing both beats spending the same number of samples on either one.

The rival hypotheses are H1 to H6 of [the topic](../../research/topics/harness-weight-loop/README.md). They were written
after the abstracts of several papers had been seen, so they are not blind predictions. The plan, the rules below and
the script that applies them were committed before the first run listed here.

**What was known beforehand.** While the workflow was being built, the starting model was sampled on 300 problems that
are now in the selection and training sets. It solved 33% with one answer, 49 to 50% when the best of up to eight was
chosen by the test shown in the prompt, and 39% with the first line of `instructions.txt` added. No score on the 400 test
problems had been seen, except those of two-step smoke runs on eight of them.

## Decision rule

`decide.py` applies these rules to the files in `results/`. It was tested on made-up results before the first run.

**Measures**, all on the 400 problems of `acecode-test`, none of which was used to train or to choose anything:

- *one answer*: share of answers that pass every test, at the temperature that suited that model best on `acecode-dev`;
- *chosen*: eight answers are drawn and the first that passes the one test shown in the prompt is handed in;
- *words*: an instruction is added to the prompt. **The harness is the words and the choice together.**
- *solved*: problems solved at least once in eight answers, at the temperature that reached most problems on `dev` after *code*;
- *code*: the same answers are judged again after `mend` has gone over them. It puts the usual imports in front and keeps only what
  the answer defines. It sees no test and changes no complete function, so it is the part of a harness that is written in code.

**Intervals.** Differences are paired by problem and by seed. Problems and seeds are resampled 10,000 times. Eight questions
are asked, so the intervals are 99.4% wide (5% divided by eight). *Above zero* and *below zero* refer to the whole
interval. Everything else is reported as not detected, with the interval.

Added on 2026-12-23, before any run that these rules apply to: three seeds say little about how much seeds vary. On made-up
data without an effect, the interval excludes zero in at most 0.3% of cases while the seeds of a difference spread by up to
about 2 points (standard deviation), in 3% at 3 points and in 9% at 6 points. So the spread is printed beside every
difference, and a verdict that rests on a difference with a spread above 3 points is reported as fragile.

| Question | Compared | Supports | Contradicts |
|---|---|---|---|
| H1, gains add up | `grpo` at step 48 and `base`, with and without the harness | both together above harness alone and above weights alone, and the harness adds at least 75% of what it added before training | both together not above the better of the two (point estimate at or below zero) |
| H2, substitutes | `self-harness` and `base` with the words, one answer | the words add at most half of what they added before training, with the change below zero, the trained model without words is at most 1 point below the starting model with them, and the words lose more than they lose on `passing`, which was trained without them (below zero) | the words add at least 75% of what they added before |
| Code part, H1 against H2 | `base`, `grpo` at step 48 and `grpo-mended`, one answer, with and without *code* | H2: *code* adds at most half of what it added before, the change is below zero, and it adds less on `grpo` than on `grpo-mended` (below zero). H1: it adds at least 75% of what it added before, and both together are above each alone | neither pattern |
| H3, the model cannot write its harness | `search-informed`, `search-blind` and `base`, one answer | informed is not above blind, neither is above `base`, and all three intervals end below 5 points | informed is above blind and above `base` |
| H4, failures matter | `grpo` at step 48 against `passing`, one answer, after *code* | above zero | below zero, or the whole interval within 1.5 points of zero |
| H5, only sharpening | `grpo` at step 48 against `base`, one answer and solved, after *code* | neither is above zero, and both intervals end below 5 points | both are above zero |
| H6, a better model improves better | `search-swap` against `search-informed`, starting model as solver, one answer | above zero | below zero |
| The loop at equal samples | `search-loop` against `grpo` at step 96 and `search-informed` at round 8, one answer, each with its own words | above both | below either |

**Amended on 2026-12-23, during the pilots and before any run that the rules are applied to.**

1. The comparison with `passing` in H2 was added after a reviewer pointed out that a harness is worth less on any better model,
   because less is left to gain, and that the first version of the rule would have called this absorption.
2. The first pilot (`grpo`, 1e-4, 32 steps) rose from 34 to 60% on `dev`, which was too much to believe, so its answers were read. In 24%
   of its answers the starting model copies type hints such as `List[int]` from the question and does not import their names, and
   in others it adds tests of its own that are wrong or that run into the length limit. A correct function then fails. When the
   same answers are judged after `mend`, the starting model reaches 54% and the trained one stays at 60%. Of a gain of 25.9
   points, 6.0 [1.2, 10.6] are left (95%, one seed, `dev`). Therefore every answer is now scored both ways; the question on the
   code part and the arm `grpo-mended` were added; and H4 and H5, which ask what the model is able to solve, are decided
   after `mend`. The questions on the harness are still decided on answers as written, because this defect is what a
   harness can mend. `mend` was written after seeing answers to `dev` problems and none to `test` problems. It
   breaks none of the 857 reference solutions that pass without it.
3. H3 and H5 predict that something is absent. On made-up data the first version of their rules called it support whenever
   nothing was detected. Now a gain of 5 points or more has to be excluded as well.
4. An independent review of the code on 2026-12-24, before any training that the rules apply to, found four faults, and
   all were mended first. `grpo` is twice as long as the other arms and met the training problems in another order. The
   placebo marked every answer as wrong that hit the length limit, and so taught brevity. `grpo-mended` did the same to answers
   that `mend` had rescued. And *solved* was measured at a temperature chosen for *chosen*; it has its own now. To see how
   often the second and third happen, the reviewer counted cut-off answers in one file of answers to `test` problems, and
   looked at no pass rate.
5. The searches were started twice. In the first attempt the computer went to sleep for two hours while the first search was being
   scored, so it was stopped and nothing of it was kept. Runs now keep the computer awake.

**Placebo.** If `shuffled` is above `base`, or `grpo` is not above `shuffled`, no gain of `grpo` is credited to the verdicts.

**If the words chosen for the harness do not beat the plain prompt** on the test problems with the starting model, H2 cannot be
tested and is reported so.

## Setup

- **Model:** Qwen2.5-Coder-0.5B-Instruct, LoRA rank 16. AdamW, constant rate after five warm-up steps, clipping at 1.
- **Problems:** AceCode-87K, two of its files, one prompt test shown and all tests used to judge. No function name is shared between
  the parts: train 5,447, `select` 96 for the search, `dev` 200 for temperatures and pilots, `test` 400.
  HumanEval is scored as well, as a task that nothing here aims at.
- **Budget:** one training step draws 8 answers to 16 problems. 48 steps are 6,144 samples. Four rounds of search measure
  17 instructions on 96 problems with 4 answers each, 6,528 samples. Step 96 and round 8 are twice that. Samples for scoring
  and pilots are outside the budget, for every arm alike.
- **Seeds:** 0, 1 and 2 for every arm. A seed fixes the order of the training problems, the same for all arms.

**Changing the weights**

| Run | What it learns from a batch of its own answers |
|---|---|
| `base` | nothing; its seeds repeat the measurement |
| `grpo` | right answers up, wrong answers down, relative to the same problem |
| `grpo-mended` | as `grpo`, with every answer judged after `mend`: trained inside the code part of the harness |
| `passing` | right answers up |
| `shuffled` | as `grpo`, with verdicts dealt out at random within each problem |
| `self-harness` | answers drawn with the words and kept by the shown test alone, learned without the words |
| `self-distill` | the distribution of the starting model after it was shown another right answer |

**Changing the harness.** The search keeps the instruction with the best mean on `select`, and measures the current one
again in every round, so that one lucky measurement does not decide.

| Run | Who writes the instructions, and for whom |
|---|---|
| `search-informed` | the model, after its score and two of its failures |
| `search-blind` | the model, shown neither |
| `search-list` | drawn from 16 lines written by hand beforehand (`instructions.txt`), which is help from outside |
| `search-swap` | the model trained by `grpo` for 48 steps writes, the starting model solves |
| `search-loop` | the trained model writes for itself |

**Order.** (1) Pilots. (2) The first three searches. Of the nine instructions they end with, the one with the best score on `dev`
becomes `harness.txt`, the words that every model is scored with. *Best* is the highest pass rate of one answer as written, at the
best of the three temperatures, among the final instructions that are not empty. If all nine are empty, it is the tried
instruction with the best mean on `select`. (3) The weights. (4) `search-swap` and `search-loop`.

**Pilots.** 32 steps at 1e-4 and 3e-4 for `grpo`, `passing` and `self-distill`, one seed, scored on `dev` only. The better rate
is used; `shuffled` and `grpo-mended` take that of `grpo`, and `self-harness` that of `passing`. All six are reported.

| Pass rate on `dev` at the best temperature, one seed | 1e-4 | 3e-4 | Used |
|---|---|---|---|
| `grpo` | 59.9% | 58.0% | 1e-4 |
| `passing` | 52.8% | 47.1% | 1e-4 |
| `self-distill` | 38.1% | 50.8% | 3e-4 |

The starting model has 34.1% there. The first pilot, `grpo` at 1e-4, ran before `mend` existed and was kept: `mend` changes how
answers are scored and not how `grpo` trains. The two rates of `grpo` are 1.9 points apart, which one seed cannot tell from
noise.

## Baselines

The starting model at its own best temperature; the same model with eight answers; an uninformed proposer; an uninformed
judge; and the same samples spent on one part alone. `base` also compares two ways to spend eight calls when the first four
fail the shown test: asking again, and showing the model a failed answer.

## Cost

One RTX 3060 with 12 GB. About 1 hour for the pilots, which were run. The searches would take about 3 hours more and the
weights about 9.

## Result

**Stopped after the pilots, so none of the eight questions is answered.** On 2026-12-24 it was decided that this computer
runs only trainings of minutes, and the series needed about 12 more hours. No arm has a file in `results/`, so `decide.py`
has had nothing to judge. The outcome is *inconclusive* because the rules were never applied, not because they were applied
and found nothing.

**What was left behind.** Of the searches only `search-informed` with seed 0 got through its four rounds, once in each
attempt. The first attempt ended with an empty instruction, and the log shows that it was scored on `test` before it broke
off: 31.4% with one answer and 52.5% with the first of eight that passes the shown test. That is in effect the starting
model. The second ended with a sentence of its own at 0.352 on `select`, against 0.318 for the plain prompt in its first
round, and was stopped before its answers to `test` were all judged. One seed, 96 problems, and a score that was also used
to choose: this is no evidence for or against H1 or H6. Anyone who resumes should know that these two test scores of the
starting model have been seen.

**What the pilots show**, on 200 development problems, with one seed and at the temperature that suited each model best:

- After 32 steps the pass rate went from 34.1% to 59.9% with `grpo`, 52.8% with `passing` and 50.8% with `self-distill`,
  each at the better of its two learning rates. The best rate and the best temperature were chosen on the same problems, so
  these numbers are flattering, and one seed cannot rank the methods.
- Most of the first gain is not better reasoning about the problem. The starting model often copies type hints without
  importing their names, or adds wrong tests of its own. When both sides are judged after `mend`, a few lines of code that
  see no test, 6.0 of the 25.9 points are left, with a 95% interval of 1.2 to 10.6 that covers the choice of problems and
  not the choice of seed.

**What follows from it.** Before a gain from training a small model is credited to the training, the starting model needs
the obvious code around it. That is a warning about baselines and not a result about H1 to H6.

**If it is resumed**, it should run on a rented GPU. The plan, the rates, `decide.py` and `run.sh` stand as they are, and
the searches start from the beginning.
