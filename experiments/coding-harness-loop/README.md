---
title: A 1.5B coding agent that edits its harness and trains inside it
status: proposed
tests: ["2612.30014#C1", "2612.28037#C1"]
---

## Hypothesis

With Qwen2.5-Coder-1.5B-Instruct as a coding agent, taking turns between edits that the model makes to its own harness and
reinforcement learning (RL) inside that harness solves more held-out problems than spending the same number of attempts on
either half alone.

Two gaps of [the topic](../../research/topics/harness-weight-loop/README.md) make it worth a run. We found no study in which
a loop beats the better single half at equal total samples below 9B, and none in which a model of 2B or less edits its harness
better than blind edits do. The published evidence points both ways:

| For | Against |
|---|---|
| At 9B, turns beat either half with the same rollouts per round ([2612.30014#C1](../../research/papers/2612.30014.md)) | Plain joint training is level with training the weights alone in three studies ([one of them](../../research/papers/2611.11499.md)) |
| An untrained 4B model improves a harness when each edit is tested before it is kept ([2609.35738#C7](../../research/papers/2609.35738.md)) | Six models of 0.8B to 1.7B gained nothing from notes they wrote for themselves ([2612.28037#C1](../../research/papers/2612.28037.md)) |

## The agent

One attempt: the model writes a program, the harness cleans it up and runs the one test that the prompt shows, and while that
test fails it calls the model again, up to four calls. The last program is handed in. It counts as solved only if it also passes
the hidden tests, which neither the agent nor the editor sees.

The harness is a set of settings, and an edit may change any of them:

| Setting | At the start | Why |
|---|---|---|
| `mend`: add the usual imports, drop all but definitions | on | Our earlier pilot credited training with 25.9 points, and 6.0 were left once both sides had this ([result](../harness-and-weights-05b/README.md#result)) |
| `fresh`: calls that see the problem alone before a failure is shown | 4 | At 1.5B asking again beats showing the failed program by 6.1 points ([2607.26117#C2](../../research/papers/2607.26117.md)) |
| `show`: the failed program, or only that it failed | program | not in play while `fresh` is 4 |
| `advice`: words added to the problem | none | |
| `repair`: words added when a failure is shown | none | not in play while `fresh` is 4 |

So the start is a good harness and not a straw man, and it is harder to improve on. The code that carries out the settings
cannot be edited: this tests a model that tunes and instructs its harness, not one that programs it.

## Decision rule

`decide.py` applies these rules to the files in `results/` and gives no verdict before every run is there. It was tried on
made-up results before the first run.

**Measure.** Share of attempts solved on the 400 problems of `acecode-test`, four attempts each, at the temperature out of three
that suits that pair of weights and harness best on `acecode-dev`. No test problem is used to train or to choose anything.

**Intervals.** Differences are paired by problem and seed, and both are resampled 10,000 times. Five comparisons carry
weight, so intervals are 99% wide (5% divided by five). *Above* and *below zero* refer to the whole interval.

| Question | Supports | Contradicts |
|---|---|---|
| Q1, the loop beats either half | `loop` is above `weights` and above `harness` | `loop` is below one of them |
| Q2, the model improves its own harness | `harness` is above `base` and above `harness-blind` | `harness` is not above `base`, and the interval ends below 5 points |

Everything else is *not detected* and is reported with its interval. A difference that varies between seeds by more than 3 points
(standard deviation) is marked fragile. If two arms differ by more than 2% in attempts spent, neither may be called better.

**What this can detect.** On made-up data (`decide.py --power`) a true gain of 5 points is found in 87% of cases when a difference
varies by 1.5 points between seeds, and in 56% when it varies by 3. A gain of 3 points is missed more often than not. No false
alarm was seen without spread between seeds, and 4% with a spread of 3 points.

**Beside the verdicts**, without a rule: the final weights and the final harness each scored without the other, the start with 16
calls an attempt, both models with one call and no harness, two other task sets, and whether the trained model writes better edits
than the starting one. The last is the question behind *recursive* self-improvement. It rests on eight edits per seed, which is too
few for a verdict.

## Setup

- **Model:** Qwen2.5-Coder-1.5B-Instruct, LoRA rank 16, AdamW at 1e-4. The rate was not tuned for this size; it is the
  better one of two for the 0.5B model, and the two arms that train share it.
- **Problems:** AceCode-87K, one shown test and at least four hidden ones. No function name is shared between training,
  development and test problems. `mbpp-test` and `humaneval` are scored as task sets that nothing here aims at. HumanEval shows no
  test that the harness could run, so there an attempt is one call.
- **RL:** as GRPO, with 16 problems and 8 attempts each per step. Every call is marked by its own program and compared with the other
  calls at the same problem, so that a failed call is not rewarded for a later success.
- **One edit:** three proposals are screened on 64 problems against the current harness. The best of them and the current one then meet
  on 128 new problems, and it is kept if the gain is larger than its standard error. No problem is used twice.
- **Budget:** 6,144 attempts in every arm, those spent on testing edits included. Scoring is outside it, for all arms alike.

| Arm | Rounds | Edits per round | RL steps per round | Attempts |
|---|---|---|---|---|
| `base` | 0 | | | 0 |
| `weights` | 4 | 0 | 12 | 48 x 128 |
| `harness` | 12 | 1 | 0 | 12 x 512 |
| `harness-blind` | 12 | 1, by an editor that sees no score and no failure | 0 | 12 x 512 |
| `loop` | 4 | 1 | 8 | 4 x (512 + 1,024) |

- **Seeds:** 0, 1 and 2. A seed fixes the order of the training problems, the same for `weights` and `loop`.
- **Order:** all arms of one seed, then the next (`run.sh`).

**Before the first run.** `pilot-loop.yaml` is a short loop on the 0.5B model that reads development problems only. With `--smoke` it
carries out every stage on a handful of problems; its scores mean nothing. It has not been run in full.

## Baselines

The starting model in the starting harness; the same with 16 calls; RL alone; edits alone; and edits by an editor that sees no
evidence.

Left out on purpose: a stronger outside model as editor, tasks rewritten during training, and RL in several harnesses. Each is a
known gain that would hide the question. If Q1 is supported they come next.

## Cost

To be filled in from the pilot.

## Result

Not run yet.
