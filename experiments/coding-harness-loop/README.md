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

**A third question, added on 2026-12-24 before any run: is a teacher worth more than a reward?** The arm `corrected` spends the same
attempts as `weights` on the same problems. It does not learn from the reward. Where the 1.5B model fails, a much larger one repairs
that program, and the 1.5B model imitates the repair if it passes all tests. What we know points both ways again:

| For | Against |
|---|---|
| Training on a verified program close to the failed one ends far above RL in program repair, at 1.7B to 14B ([2611.35651#C3](../../research/papers/2611.35651.md)) | Imitating a teacher's own full trajectories made a 9B coding agent worse ([2611.21020#C2](../../research/papers/2611.21020.md)) |
| Corrections written by a stronger model raise a 9B agent from 23.3 to 44.3% over three benchmarks ([2609.24974#C1](../../research/papers/2609.24974.md)) | With a teacher behind an API, imitating its solutions left a 1.7B model at 34.0% on code, where RL reached 36.3% ([EvoOPD, table 2](https://arxiv.org/abs/2611.06542), one seed, not yet in our base) |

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

**Measure.** Share of attempts solved on the 400 problems of `acecode-hard-test`, four attempts each, at the temperature out of
three that suits that pair of weights and harness best on `acecode-hard-dev`. No test problem is used to train or to choose anything.

**Intervals.** Differences are paired by problem and seed, and both are resampled 10,000 times. Six comparisons carry
weight, two for each question, so intervals are 99.2% wide (5% divided by six). *Above* and *below zero* refer to the whole interval.

| Question | Supports | Speaks against it |
|---|---|---|
| Q1, the loop beats either half | `loop` is above `weights` and above `harness` | *contradicts*: `loop` is below one of them |
| Q2, the model improves its own harness | `harness` is above `base` and above `harness-blind` | *no gain of 5 points*: `harness` is not above `base`, and the interval ends below 5 points. A smaller gain stays possible |
| Q3, repairs teach more than RL | `corrected` is above `weights` and above `base` | *contradicts*: `corrected` is below `weights` |

Everything else is *not detected* and is reported with its interval. A difference that varies between seeds by more than 3 points
(standard deviation) is marked fragile. A question whose arms differ by more than 2% in attempts spent gets no verdict. Neither do
runs with different judges, servers or settings, or with uncommitted changes.

**What this can detect.** A verdict needs a lead over two arms at once. On made-up data (`decide.py --power`, 500 experiments each)
a true lead is found this often:

| True lead over both | Seeds do not differ | They differ by 1.5 points | By 3 points | By 1.5, and each arm suits other problems |
|---|---|---|---|---|
| 3 points | 31% | 19% | 12% | 3% |
| 5 points | 99% | 77% | 42% | 19% |
| 7 points | 100% | 99% | 76% | 52% |
| 10 points | 100% | 100% | 98% | 90% |

So *not detected* says little about leads below 7 points. The last column assumes that each arm helps some problems and harms
others by 20 points (standard deviation), which is a guess. No lead was found where there was none in more than 2% of cases for one comparison, and
never for two at once.

**Beside the verdicts**, without a rule: the final weights and the final harness each scored without the other, the start with 16
calls an attempt, both models with one call and no harness, two other task sets, and whether the trained model writes better edits
than the starting one. The last is the question behind *recursive* self-improvement. It rests on eight edits per seed, which is too
few for a verdict.

## Setup

- **Model:** Qwen2.5-Coder-1.5B-Instruct, LoRA rank 16, AdamW at 1e-4. The rate was not tuned for this size; it is the
  better one of two for the 0.5B model, and the three arms that train share it. It was picked for RL and not for imitation.
- **Problems:** the part of AceCode-87K that 30% to 60% of the 80 answers recorded there solve, all by other models: 4,185 to
  train on, 200 for development, 400 for the test, with one shown test and at least four hidden ones each. No function name is
  shared between training, development and test problems. That does not catch a task under another name: about 9 of the 400 test
  problems share at least 80% of their tests with a training problem. All arms that train meet the same ones. `mbpp-test` and `humaneval` are scored as task sets that nothing here aims at. HumanEval shows no
  test that the harness could run, so there an attempt is one call.
- **RL:** as GRPO, with 16 problems and 8 attempts each per step. Every call is marked by its own program and compared with the other
  calls at the same problem, so that a failed call is not rewarded for a later success.
- **One edit:** three proposals are screened on 64 problems against the current harness. The best of them and the current one then meet
  on 128 new problems, and it is kept if the gain is larger than its standard error. With fewer than three usable proposals the attempts
  left over go into this last test. No problem is used twice. Edits are tested at temperature 1, where the attempts are sampled, while
  the final score uses the best of three, so an edit that only helps at 1 can come to nothing.
- **One repair:** the teacher is DeepSeek V4.1 Flash (1214) over OpenRouter, with low reasoning effort, always from the same provider. It
  sees the problem and the failed program, never the hidden tests, and is asked for as few changes as possible. A repair is imitated
  if it passes all tests and has at most 512 tokens. It answers the same prompt as the failed program. Replies are kept in `runs/`.
- **Budget:** 6,144 attempts in every arm, those spent on testing edits included. Scoring is outside it, for all arms alike.

| Arm | Rounds | Edits per round | RL steps per round | Attempts |
|---|---|---|---|---|
| `base` | 0 | | | 0 |
| `weights` | 4 | 0 | 12 | 48 x 128 |
| `harness` | 12 | 1 | 0 | 12 x 512 |
| `harness-blind` | 12 | 1, by an editor that sees no score and no failure | 0 | 12 x 512 |
| `loop` | 4 | 1 | 8 | 4 x (512 + 1,024) |
| `corrected` | 4 | 0 | 12, on repairs instead of RL | 48 x 128, and about 2,700 repairs by the teacher |

- **Seeds:** 0, 1 and 2. A seed fixes the order of the training problems, the same for `weights`, `loop` and `corrected`.
- **Order:** all arms of one seed, then the next (`run.sh`). Start the server with `SEED=<seed>` for each, or its random numbers repeat.

**Before the first run.** Everything below was measured on 2026-12-24 on training or development problems, at temperature 1 with one or two attempts a
problem, and only the difficulty of the problems was chosen from it.

| 1.5B starting model | Problems | One call, no harness | Starting harness |
|---|---|---|---|
| All of AceCode, as in our earlier experiment | 100 | 73% | 80% |
| Solved by 10 to 30% of the recorded answers | 40 | | 14% |
| Solved by 30 to 50% | 40 | | 53% |
| The range used here, 30 to 60% | 100 | 44% | 56% |

On all of AceCode little was left to gain, so the arms could hardly have been told apart. In the hardest range 80% of the problems were
never solved, and those teach nothing. The range is defined by other models and not by ours, so that no problem was picked for a
lucky or unlucky attempt of the model under test.

Most edits that the 1.5B model proposes can be read (21 of 24, and 23 of 24 from the blind editor), but they are general advice or
changes of numbers. With the 0.5B model 13 of 24 could be read. Smoke runs carried out every stage with both models, on the
easier problems, and the `base` arm on the ones used here; on a handful of problems their scores mean nothing. The stages of `corrected`
ran with the 0.5B model and a stand-in for the teacher on our own computer, which knew the reference solutions. **No request has been
sent to the real teacher**, so how many of its repairs pass is not known. No run has been made in full. `pilot-loop.yaml` is a short
loop on the 0.5B model that reads development problems only.

## Baselines

The starting model in the starting harness; the same with 16 calls; RL alone; edits alone; and edits by an editor that sees no
evidence.

`corrected` has help that no other arm has, and its cost is reported beside its score. It also differs from `weights` in two ways at once,
who wrote the target and that nothing is pushed away. If it wins, imitating the model's own passing programs is the next arm to add.

Left out on purpose: a stronger outside model as editor, tasks rewritten during training, and RL in several harnesses. Each is a
known gain that would hide the question. If Q1 is supported they come next.

## Cost

Three seeds take about 278,000 attempts, 92,000 of them inside the budgets and the rest for scoring. An attempt took 1.9 calls and 234
tokens in the measurement above, so about 65 million tokens have to be sampled.

| Part | Hours | From |
|---|---|---|
| Sampling | 2 to 3.5 | 5,000 to 10,000 tokens/s, a guess for a 24 GB card and not a measurement |
| Judging programs | 8 to 9.5 | 0.1 to 0.12 s an attempt on this computer |
| 384 training steps | about 1.5 | 15 s a step, our guess from 9 s with the 0.5B model |
| Waiting for the teacher | 1 to 2.5 | 144 steps of half a minute to a minute, a guess; requests of a step go out together |

That is 12 to 17 hours on one rented card. RunPod lists an RTX 4090 at [$0.34 an hour in its community cloud and $0.89 in its secure
one](https://www.runpod.io/gpu-models/rtx-4090), so **4 to 15 dollars**. The page is undated, so check the price first. Judging
takes most of the time and needs processors and not a GPU, so running it beside the sampling is the first thing to improve.

**The teacher** adds an estimated **6 to 16 dollars** for about 8,100 repairs of 1,000 to 3,000 tokens, at DeepSeek's own $0.15 and
$0.60 per million tokens read and written ([list](https://openrouter.ai/api/v1/models/deepseek/deepseek-v4.1-flash-1214/endpoints), 2026-12-24). On
weekdays it charges **twice that** from 01:00 to 04:00 and from 06:00 to 10:00 UTC. The length of its answers is a guess until a few have been asked for.
Set a credit limit on the key. What leaves the machine is public problems and programs of the 1.5B model.

**May we train on its answers?** [DeepSeek's terms](https://cdn.deepseek.com/policies/en-US/deepseek-open-platform-terms-of-service.html), in effect since
2026-04-29, allow using outputs for "training other models (such as model distillation)". Every request also sets `enforce_distillable_text`, with
which OpenRouter [serves only models whose author allows it](https://openrouter.ai/docs/guides/routing/provider-selection).

**Where it can run.** Programs are normally judged in a Docker container, and
[a RunPod Pod cannot start Docker](https://docs.runpod.io/pods/overview). There they go to the jail described in
[`training/`](../../training/README.md), for all arms and seeds alike. Its tests have to pass on the rented machine before the first run. On
this computer the series would take longer than the minutes that local runs are limited to.

**Order.** One seed first. Its real time and price decide whether seeds 1 and 2 follow. Its scores do not: whatever they are, no
verdict is given on one seed and no setting is changed.

## Result

Not run yet.
