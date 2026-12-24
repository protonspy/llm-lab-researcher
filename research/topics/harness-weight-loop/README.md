---
title: Training a small model that improves its own harness and weights
question: When a small model improves both its harness and its weights, which of the two carries the gain, and does doing both in a loop beat the same budget spent on one?
updated: 2026-12-23
hypotheses:
  - id: H1
    says: Harness and weights fix different failures, so their gains add up.
    rivals: [H2, H7]
    predicts: The harness adds as much on trained weights as on the original ones, and both together beat the better of the two at equal samples.
    for: ["2610.10426#C4", "2610.11655#C1", "2612.30014#C1", "2609.00196#C1", "2610.22791#C1", "2612.06756#C4", "2611.11499#C1", "2612.36154#C3"]
    against: ["2605.08741#C1", "2606.25447#C1", "2611.11499#C2", "2611.11499#C3", "2610.11655#C2", "2612.25716#C2", "2608.02276#C1", "2612.36154#C2", "2610.36469#C3"]
    challenged: 2026-12-23
    verdict: disputed
  - id: H2
    says: Harness and weights are substitutes. Training absorbs what the harness supplied.
    rivals: [H1, H7]
    predicts: After training on what the harness produced, the model with a plain prompt reaches the score of the original model with the harness, and the harness then adds much less than before.
    for: ["2605.08741#C1", "2610.11655#C2", "2611.11499#C3", "2609.24974#C1"]
    against: ["2609.24974#C3", "2610.11655#C3", "2605.08741#C2", "2610.10426#C4", "2610.22791#C4", "2606.25447#C1"]
    challenged: 2026-12-23
    verdict: disputed
  - id: H3
    says: A small model cannot write a better harness for itself. Split from H7 on 2026-12-23, because the challenge showed that the two need different evidence; the wording is that of the first version.
    rivals: [H6]
    predicts: On problems not used for selection, edits written by the model after seeing its failures do no better than edits written blind, and neither beats the starting harness given the same number of samples.
    for: ["2612.28037#C1", "2609.35738#C1", "2612.25716#C3", "2609.35738#C4"]
    against: ["2609.35738#C3", "2612.36154#C1"]
    challenged: 2026-12-23
    verdict: disputed
  - id: H4
    says: Learning from failures matters, so reinforcement learning beats training on verified successes at equal samples.
    rivals: [H5]
    predicts: At the same prompts, samples and reward, GRPO beats fine-tuning on the passing samples, also when both are sampled at their own best temperature.
    for: ["2505.13697#C1", "2610.25812#C1", "2610.07405#C1", "2611.38446#C3", "2505.13697#C3", "2612.00364#C2", "2610.25812#C4"]
    against: ["2611.35651#C1", "2612.08936#C1", "2504.11343#C1", "2505.13697#C2", "2612.25716#C6", "2504.11343#C2"]
    challenged: 2026-12-23
    verdict: disputed
  - id: H5
    says: At this size every method mostly sharpens the model, making likely answers likelier.
    rivals: [H4]
    predicts: The gain shrinks to near zero against the original model at its own best temperature, and problems solved at least once in many samples do not increase.
    for: ["2611.37158#C1", "2611.37158#C2", "2612.00364#C4", "2610.25812#C3", "2610.34894#C4", "2610.07405#C4", "2612.19439#C2", "2610.34894#C1", "2609.39321#C3"]
    against: ["2612.19439#C3", "2612.19439#C6", "2612.00364#C3", "2611.37158#C3", "2610.34894#C3", "2609.39321#C1", "2610.01509#C2", "2610.01509#C5"]
    challenged: 2026-12-23
    verdict: disputed
  - id: H6
    says: A better model is also a better improver, so the loop is recursive.
    rivals: [H3]
    predicts: With the solver held fixed, harness edits proposed by the trained model beat those proposed by the original one.
    for: ["2609.35738#C1", "2610.13025#C1", "2608.06301#C1", "2608.06301#C2", "2603.19461#C2", "2603.19461#C4", "2612.16674#C1", "2612.36154#C4"]
    against: ["2610.22791#C3", "2612.14010#C1", "2612.16674#C7", "2605.30621#C1"]
    challenged: 2026-12-23
    verdict: disputed
  - id: H7
    says: What a harness adds is mostly more samples and lucky selection.
    rivals: [H1, H2]
    predicts: Given the same number of samples and the same way of choosing, the starting harness does as well as the evolved one on problems not used for selection.
    for: ["2607.12227#C1", "2607.12227#C2", "2612.06756#C7", "2610.04433#C5", "2610.10426#C6", "2610.27889#C2", "2610.22466#C4", "2610.22466#C2", "2612.14010#C2", "2610.05533#C3"]
    against: ["2610.22466#C1", "2611.11342#C1", "2610.11655#C1", "2609.00196#C3"]
    challenged: 2026-12-23
    verdict: disputed
---

# Training a small model that improves its own harness and weights

When a small model improves both its harness and its weights, which of the two carries the gain, and does doing both in a
loop beat the same budget spent on one? The harness is everything around the model: the prompt, tools and scaffold code,
retries, and the choice between answers.

## Answer

Neither side carries the gain in general, and a loop is not better by itself. We infer that which side carries more depends
on what the starting harness lacks and on how strong the training is. For Qwen3-8B on two classification tasks, harnesses
that added 4.9 and 49.0 points before training added nothing afterwards ([2605.08741#C1](../../papers/2605.08741.md)).
Within one study and one recipe, on planning tasks, the gains add up for a 4B model and replace each other for a 9B one
([2610.11655#C1](../../papers/2610.11655.md), [2610.11655#C2](../../papers/2610.11655.md)). One study gives a loop and each
side alone the same rollouts per round, and there the loop wins, by 4 to 18 points over the better side at 9B
([2612.30014#C1](../../papers/2612.30014.md)). It is not a rule. Plain joint training ends level with training the weights
alone in three other studies ([2611.11499#C2](../../papers/2611.11499.md), [2612.36154#C2](../../papers/2612.36154.md),
[2610.36469#C3](../../papers/2610.36469.md), the last too small to rank its arms), though each study's full method, with
extra coordination, credit for edits or a population of harnesses, ends ahead of it
([2611.11499#C1](../../papers/2611.11499.md), [2612.36154#C3](../../papers/2612.36154.md),
[2610.36469#C1](../../papers/2610.36469.md)). In another, with a 35B model on Terminal-Bench 2, changing only which tasks
each side receives moves the loop from 26.9 to 44.6 ([2612.06756#C3](../../papers/2612.06756.md)), against 34.9 for the
better harness-only system ([2612.06756#C1](../../papers/2612.06756.md)).

Two limits matter for a small model. At 2B, one loop beats either side by about 10 points on SearchQA, but total budgets
differ and checkpoints are chosen on the test set ([2609.00196#C1](../../papers/2609.00196.md),
[2609.00196#C2](../../papers/2609.00196.md), [2609.00196#C5](../../papers/2609.00196.md)). And in several of these studies a
stronger outside model writes the harness, so "its own harness" is not literal ([2610.11655#C4](../../papers/2610.11655.md),
[2609.00196#C6](../../papers/2609.00196.md), [2610.36469#C6](../../papers/2610.36469.md)). That the gain in improving itself
grows from round to round has not been shown by anyone we read. Our own test on a 0.5B model was stopped after its pilots
and does not answer the question ([below](#our-experiment)).

## Hypotheses

**H1, the gains add up: disputed. Certainty low.** Whether they do changes with the model inside a single study, and with
the task in another. On planning, the 4B model goes from 0.164 to 0.297 with the evolved harness, 0.290 with trained weights
and 0.379 with both ([2610.11655#C1](../../papers/2610.11655.md)), while the 9B model gets 0.442, 0.454 and 0.449 from the
same recipe ([2610.11655#C2](../../papers/2610.11655.md)). For Qwen3.5-9B with separately trained harness editors, the
edited harness is worth 9.3 points on average to the original weights and 5.0 to fine-tuned ones, where 12.8 on ALFWorld and
0.4 on WebShop hide behind the average, and each patch is scored on the tasks it was written from
([2608.02276#C1](../../papers/2608.02276.md)). The one exact addition, 78, 82, 82 and 86 of 102 terminal tasks for
Qwen3.5-9B, has one evaluation per cell and a spread of about 2 tasks ([2610.10426#C4](../../papers/2610.10426.md)).
*Strongest attack:* a harness that helped the original weights was repeatedly worth nothing, or did harm, on trained ones
([2605.08741#C1](../../papers/2605.08741.md), [2606.25447#C1](../../papers/2606.25447.md),
[2612.25716#C2](../../papers/2612.25716.md)). H1 does not survive that as a general rule.

**H2, substitutes: disputed. Certainty moderate that a harness often loses value after training, low that absorption is the
reason.** After Qwen3-8B was trained on what its harness produced, putting the harness back added nothing on two
classification tasks where it had added 4.9 and 49.0 points, and on the second it cost 7.2
([2605.08741#C1](../../papers/2605.08741.md)). The mathematics task of that study compares different measures
([2605.08741#C4](../../papers/2605.08741.md)), and its teacher saw the reference solutions
([2605.08741#C5](../../papers/2605.08741.md)). *Strongest attack:* the value also disappears when the model never saw the
harness, from 21.6 points to about zero at 7B and from 12.6 to 3.6 at 3B ([2606.25447#C1](../../papers/2606.25447.md)), and
training without any harness can pass the original model with it ([2605.08741#C2](../../papers/2605.08741.md)). We infer
that a better model leaves less to gain, so the loss alone proves nothing. The first prediction fails in places. On USPTO,
training Qwen3.5-9B on all its own trajectories under the harness, failures included, left it at the untrained 12.0%
([2609.24974#C3](../../papers/2609.24974.md)), and on web tasks the trained 9B model without the harness stays far below the
original with it, 0.216 and 0.231 against 0.344 ([2610.11655#C3](../../papers/2610.11655.md)). The second fails for a 35B
policy trained by RL inside its harness: under the starting harness it only matches the original policy with the evolved one
(64.4 against 64.5%), and yet the evolved harness still adds 5.1 points to it, against 3.5 before
([2610.22791#C2](../../papers/2610.22791.md), [2610.22791#C3](../../papers/2610.22791.md),
[2610.22791#C4](../../papers/2610.22791.md)). We found no study that trains to the same plain score with and without the
harness and then compares.

**H3, a small model cannot write a better harness for itself: disputed. Certainty low, from three studies that differ in
what is written.** Prose failed at the smallest sizes: six models of 0.8B to 1.7B wrote notes for themselves over 1,200
tasks and gained nothing measurable, even with a perfect judge, though three of them solve no practice task at all
([2612.28037#C1](../../papers/2612.28037.md)). At 9B it helped within an episode, from 22 to 32% on AppWorld in one run
([2612.36154#C1](../../papers/2612.36154.md)). Code that is kept only when it scores better can work. On 15 unseen families
in varied formats, five kept edits take an untrained 4B model from about 0.47 to about 0.63, still below one fixed Python
tool at 0.71 ([2609.35738#C7](../../papers/2609.35738.md)). A single edit by the same model scores below the unedited
harness on average ([2609.35738#C1](../../papers/2609.35738.md)). So "cannot" looks wrong at 4B, though not at equal
samples. *What is missing:* that study matches neither samples nor a blind writer. We infer that an untrained writer needs
the check, because its average edit does harm. The writing matters too: under the same check, trained writers reach 0.70
against 0.59 ([2609.35738#C3](../../papers/2609.35738.md)).

**H4, failures matter: disputed. Certainty moderate that there is no general winner.** GRPO leads training on passing
samples by 2.6 to 4.7 points in four models of 0.5B to 3B on GSM8K ([2505.13697#C1](../../papers/2505.13697.md)) and by 5.8
points in a 1.5B model ([2610.07405#C1](../../papers/2610.07405.md)). On Countdown the order depends on the model
([2505.13697#C2](../../papers/2505.13697.md)). In code repair with 400 samples, passing samples win in three of three models
([2611.35651#C1](../../papers/2611.35651.md)), where 78 to 98% of the GRPO updates had equal rewards and therefore no
gradient ([2611.35651#C2](../../papers/2611.35651.md)). Adding the failed samples brings supervised training within 2 points
of GRPO on GSM8K in six models ([2505.13697#C3](../../papers/2505.13697.md)), and one method averages 0.91 with them and
0.59 without ([2611.38446#C3](../../papers/2611.38446.md)). *Strongest attack:* several large leads of GRPO are over samples
drawn once ([2610.25812#C1](../../papers/2610.25812.md), [2612.00364#C1](../../papers/2612.00364.md)), and with fresh
samples and a clipped weight the gap was 0.2 to 0.8 points ([2504.11343#C1](../../papers/2504.11343.md)). In Lean proving,
training on successes was level with the best of three GRPO designs and 8 to 11 points ahead of the other two, one run per
arm ([2612.08936#C1](../../papers/2612.08936.md)). But three rounds of fresh samples recovered only 3.2 of 10.9 points
([2610.25812#C4](../../papers/2610.25812.md)), and GRPO's largest lead, 17.9 points for a 1.5B model on Countdown, is over
fresh samples ([2505.13697#C2](../../papers/2505.13697.md)). We infer that failures can help only where a group of answers
has both kinds.

**H5, only sharpening: disputed. Certainty moderate that coverage does not grow in short training on familiar mathematics,
low that temperature explains the gain.** On MATH-500 a 1.5B model sampled at 0.6 already equals its GRPO version sampled at
1.0, but with both at 0.6 GRPO is still 4.2 points ahead ([2611.37158#C1](../../papers/2611.37158.md)). A vote over 16
answers of the original beats one answer of the trained model, which solves no more problems in 16 tries
([2611.37158#C2](../../papers/2611.37158.md)). Much of a change can be form. In released pairs, finishing in time is 82% of
it at tight token budgets and 45% at the models' own budget ([2610.34894#C1](../../papers/2610.34894.md)). *Strongest
attack:* cooling every token to 0.1 gives 0.736 where GRPO gives 0.825 ([2612.00364#C3](../../papers/2612.00364.md)), and on
Countdown with a reasoning prompt both predictions fail for a 0.6B model in non-thinking mode. No prompt or temperature that
was tried recovers the gain ([2612.19439#C6](../../papers/2612.19439.md)), and at 2,048 samples it solves 75 problems that
the original never does and loses 10, against a noise floor of 21.5, or 56 and 20 with a second seed
([2612.19439#C3](../../papers/2612.19439.md)). With an answer-only prompt the same recipe does sharpen, and pass@1024 falls
from 0.360 to 0.140 ([2612.19439#C2](../../papers/2612.19439.md)). We infer that "every method" is wrong, and that "mostly,
in short runs" is what survives.

**H6, a better model is a better improver: disputed. Certainty moderate for one step of training on edits, none for
recursion.** Three cases have to be kept apart. *A writer trained to write edits* gets better at it: a single edit of a 4B
model goes from 0.32 to 0.62 on unseen families ([2609.35738#C1](../../papers/2609.35738.md)), and training a 27B editor,
with everything else fixed, lifts held-out Polyglot from 61.8 to 78.0% and SWE-bench Verified from 46.0 to 51.0%, the second
with P = .086 ([2610.13025#C1](../../papers/2610.13025.md)). *A generally stronger model* writes better harnesses from a
weak start ([2608.06301#C1](../../papers/2608.06301.md), [2608.06301#C2](../../papers/2608.06301.md)), and all writers add
less, on average, to a better one ([2608.06301#C3](../../papers/2608.06301.md)). Averaged over three solvers, seven writers
from 9B to Claude Opus 4.6 differ by at most 3.1 points ([2605.30621#C1](../../papers/2605.30621.md)). *A writer trained
only to solve tasks*, which is what the loop needs, has not been tested cleanly, and two traces disagree. A trained 35B
policy wrote a harness worth 64.5% to the original policy, against 64.3% for the first one and 65.2% after six more
proposals by the untrained policy ([2610.22791#C3](../../papers/2610.22791.md)). A reviser taken from a jointly trained 9B
model gave 87.9 against 83.6 for an untrained one, in one run each ([2612.36154#C4](../../papers/2612.36154.md)). *Strongest
attack, on "recursive":* evolved improvers can beat the initial one with frozen weights
([2603.19461#C2](../../papers/2603.19461.md)), but from a repaired start the lead is 5.6 points and both end below that
start ([2612.16674#C1](../../papers/2612.16674.md)). Later improvers beat the first in 18 of 40 cases and lose in 18, with
all eight wins of one run against none in two others ([2612.14010#C1](../../papers/2612.14010.md)). Gains shrink from round
to round in two loops ([2610.22791#C2](../../papers/2610.22791.md), [2612.06756#C5](../../papers/2612.06756.md)), though the
second also lowers its learning rate on the way. Whether improving speeds up is open, since the one test of it could not
tell a strong model from a weak one ([2612.16674#C4](../../papers/2612.16674.md)).

**H7, more samples and lucky selection: disputed. Certainty moderate that selection flatters a harness, low on how much is
left.** A harness evolved by frontier models on 45 tasks gave nothing on average on 34 others, +1.2, 0.0 and -1.4 points for
three models ([2607.12227#C1](../../papers/2607.12227.md)). With five tries a task plain retries solved more than an evolved
harness, 82.0 against 79.0%, a gap that comes from the smallest of the three ([2607.12227#C2](../../papers/2607.12227.md)).
For a 35B model, harness search ended level with the same rollouts spent on sampling and refining on three of four
benchmarks ([2612.06756#C7](../../papers/2612.06756.md)). Of 17 edits that had won their search, 9 helped on the next split
([2610.10426#C6](../../papers/2610.10426.md)). On 41 failed tasks, simply running again gives 0.585 and the fix that the
failures suggested 0.634, p = .29 ([2610.04433#C5](../../papers/2610.04433.md)). *Strongest attack:* over 21 significant
search gains, extra compute explains 14% on average and shortcuts in the benchmark at least 54%, but the mix changes by
benchmark, and on SWE-bench Verified the two explain about a tenth ([2610.22466#C1](../../papers/2610.22466.md)). Most of
the gain there is lost on other tasks ([2610.22466#C2](../../papers/2610.22466.md)). We infer that selection misleads there,
shortcuts on ALFWorld and LiveMath, and compute on CREATE. And notes that a larger teacher wrote after seeing failures beat
the same search without them by 4.0 points ([2611.11342#C1](../../papers/2611.11342.md)), a gain that did not show in full
conversations ([2611.11342#C3](../../papers/2611.11342.md)).

**If all of them were false**, trained weights with a plain prompt would stay below the original with the harness, the value
of a harness would change with how well it fits the weights and not with how much was trained, and the order of steps would
matter. Some of the evidence looks like the last two, and not like the first, which fails in several studies
([2605.08741#C2](../../papers/2605.08741.md), [2606.25447#C1](../../papers/2606.25447.md),
[2610.11655#C2](../../papers/2610.11655.md)). In a run that collapsed, one harness cost 4.0 points on the solver it was
paired with and 17.0 on the next stage's solver, itself degraded ([2611.11499#C4](../../papers/2611.11499.md)), and a 2B
policy moved to an interface with a higher ceiling fell from 85.05 to 72.90% until it was trained there
([2610.37255#C2](../../papers/2610.37255.md)). This points to an eighth explanation, **fit**: what a harness adds depends on
which failures it mends and on whether the weights were trained inside it. We wrote it after the reading, so nothing above
counts as support.

## Map

- **Search over harnesses, weights frozen.** A model reads its failures and rewrites its scaffold
  ([2603.19461](../../papers/2603.19461.md), [2607.12227](../../papers/2607.12227.md)). The re-evaluations ask what is left
  against retries, on other tasks and with more attempts ([2610.27889](../../papers/2610.27889.md),
  [2610.22466](../../papers/2610.22466.md), [2610.04433](../../papers/2610.04433.md)).
- **From harness to weights.** The harness produces better answers than the model alone, and the model is trained on them,
  which is self-distillation with the harness as teacher ([2605.08741](../../papers/2605.08741.md)), or a stronger model
  rewrites its steps under the harness's guidance ([2609.24974](../../papers/2609.24974.md)).
- **Both, one after the other.** Prompt optimisation and fine-tuning on own traces
  ([2407.10930](../../papers/2407.10930.md)), then evolved harness code and adapters
  ([2610.11655](../../papers/2610.11655.md), [2608.02276](../../papers/2608.02276.md)).
- **Both in a loop.** Alternating short phases ([2609.00196](../../papers/2609.00196.md),
  [2610.10426](../../papers/2610.10426.md), [2610.22791](../../papers/2610.22791.md),
  [2612.30014](../../papers/2612.30014.md)) or training a writer and a solver together
  ([2611.11499](../../papers/2611.11499.md), [2612.36154](../../papers/2612.36154.md)), or a population of harnesses
  ([2610.36469](../../papers/2610.36469.md)).
- **The learning signal.** Passing samples only, or failures too ([2504.11343](../../papers/2504.11343.md),
  [2610.25812](../../papers/2610.25812.md), [2505.13697](../../papers/2505.13697.md),
  [2611.35651](../../papers/2611.35651.md)).
- **The improver itself.** Train or evolve whoever writes the edits ([2612.14010](../../papers/2612.14010.md),
  [2610.13025](../../papers/2610.13025.md), [2609.35738](../../papers/2609.35738.md),
  [2612.16674](../../papers/2612.16674.md)).

## What holds up

- **A harness is often worth less after training, sometimes nothing.** Found with 2B to 9B models by separate groups, for
  harnesses the model was trained on and for those it never saw ([2605.08741#C1](../../papers/2605.08741.md),
  [2606.25447#C1](../../papers/2606.25447.md), [2611.11499#C3](../../papers/2611.11499.md),
  [2609.00196#C3](../../papers/2609.00196.md)). It is not a rule: one short update left the value unchanged
  ([2610.10426#C4](../../papers/2610.10426.md)), it held on web tasks at 9B ([2610.11655#C3](../../papers/2610.11655.md)),
  and it grew for 35B weights trained inside the evolving harness ([2612.06756#C4](../../papers/2612.06756.md),
  [2610.22791#C4](../../papers/2610.22791.md)).
- **Asking again beats showing a small model its failed program.** At 1.5B and 3B by 6.1 and 6.9 points
  ([2607.26117#C2](../../papers/2607.26117.md)), and at 0.5B to 1.5B on tasks failed eight times, 26 solved against 8
  ([2606.31511#C1](../../papers/2606.31511.md)).
- **An edit must be tested before it is kept.** Unchecked edits lose tasks ([2612.25716#C4](../../papers/2612.25716.md)),
  and the average edit of an untrained 4B model is worse than none ([2609.35738#C1](../../papers/2609.35738.md)).
- **Scores on the tasks used for the search usually overstate the gain** ([2612.14010#C2](../../papers/2612.14010.md),
  [2610.22466#C2](../../papers/2610.22466.md), [2610.05533#C3](../../papers/2610.05533.md)).
- **Training only on the first model's passing answers is weak.** GRPO is about 7 to 12 points ahead of it in two groups'
  work, in one of them with far more samples ([2610.25812#C1](../../papers/2610.25812.md),
  [2612.00364#C1](../../papers/2612.00364.md)).

## What is disputed

- **Add up or replace each other?** For Qwen3.5-9B they add on terminal tasks ([2610.10426#C4](../../papers/2610.10426.md)),
  replace each other on planning ([2610.11655#C2](../../papers/2610.11655.md)), and training adds nothing on web tasks
  ([2610.11655#C3](../../papers/2610.11655.md)). Task, thinking mode and amount of training all differ.
- **Which carries more?** Weights in [2612.30014#C2](../../papers/2612.30014.md) on WebShop and DBBench, from a weak first
  harness. The prompt in all eight comparable pairs of [2407.10930#C1](../../papers/2407.10930.md), where the weight step is
  one light round. We infer that the answer follows the strength of each arm.
- **Do more problems become solvable?** Coverage grows with full post-training of 3B to 4B models
  ([2610.01509#C2](../../papers/2610.01509.md)) and shrinks on code benchmarks, at five samples, when a 4B or 7B model gets
  GRPO on top ([2609.39321#C3](../../papers/2609.39321.md)). The 1.5B model of that paper gains
  ([2609.39321#C1](../../papers/2609.39321.md), [2609.39321#C2](../../papers/2609.39321.md)). Starting point and budget
  differ.
- **Does a loop beat the better side at a matched budget?** Yes in [2612.30014#C1](../../papers/2612.30014.md), where the
  writer is trained and the first harness is weak. No in [2612.36154#C2](../../papers/2612.36154.md) without special credit
  for edits, and in the 30-step comparison of [2610.36469#C3](../../papers/2610.36469.md), which is too small to rank its
  arms ([2610.36469#C4](../../papers/2610.36469.md)). A loop against the harness alone wins or loses with the design
  ([2612.06756#C2](../../papers/2612.06756.md)).

## What nobody has shown

- That a loop beats the better single side at equal *total* samples, with held-out checkpoints, below 9B.
- What a model trained inside a harness scores without it, next to one trained to the same score outside it.
- That a model of 2B or less writes itself a harness that beats blind edits at equal samples.
- How the gap between GRPO and passing samples moves when only the refresh rate changes.
- Any gain in improving that grows from one generation to the next.

## Our experiment

[harness-and-weights-05b](../../../experiments/harness-and-weights-05b/README.md) was planned to test H1 to H6 with
Qwen2.5-Coder-0.5B-Instruct on short Python problems, at equal samples and with three seeds. It was stopped after its pilots on
2026-12-24, because the rest needed about 12 hours of training on a local computer. **It therefore says nothing on H1 to H6.**

Its first pilot still matters for reading this literature. Training seemed to add 25.9 points on development problems. The
original model often failed because it copied type hints without importing their names, or added wrong tests of its own. With
both mended by a few lines of code, on both sides, 6.0 points were left (one seed, 95% interval 1.2 to 10.6). We infer that a
gain from training a small model should not be read as better reasoning before the original model has been given the obvious
harness.

## Experiments worth running

These need hours of training and three seeds, so they are plans for a rented GPU. The code, the rules and the learning rates
of the stopped experiment are ready for the second and the fourth.

1. **Trained inside against trained outside.** Train to the same score with and without the harness, then test each model
   both ways. This separates absorption (H2) from having less left to gain. The arm `grpo-mended` of our experiment is a
   first version.
2. **Equal total samples.** Weights, harness, harness first then weights, and a loop, counting the samples spent on scoring
   edits, with the last checkpoint and one test pass.
3. **Who writes.** One frozen solver and the same failures, given to the original model, one trained on tasks and one
   trained on edits. Compare the mean of many edits and not the best one, and report invalid edits apart (H6).
4. **Failures masked.** GRPO against the same update without the failed samples, at several refresh rates (H4).

## Method

All searches were new. The hypotheses H1 to H6 were written after the abstracts and summaries of several of these papers had
been seen, so they are not blind predictions; H7 was split from H3 after the challenge, and "fit" was written after the
reading.

- **Finding.** Eleven searches on alphaXiv in two rounds, all by the author of this dossier and not by separate scouts, with
  failures and null results as an angle of their own. The challengers ran 19 more. The topic holds 50 papers, of which 40
  were read in full or nearly so. The others were filed and not read, among them the origin of GRPO, 2402.03300.
- **Reading and audit.** Every note was audited against the paper by an agent that did not write it. Of the 237 claims as
  first written, 110 were narrowed and 2 were wrong, mostly because they reached further than the paper or let an average
  hide a split. Of 88 relations between claims whose audit we counted, 33 were changed or removed. This dossier was audited
  the same way. That changed the answer, the reading of H2 and two inferences.
- **Challenge.** Four challengers, one or two hypotheses each, were not told which answer we expected. They brought in 20
  papers, split H7 from H3, and made our experiment compare the model trained on harness answers with one trained on its own
  passing answers.
- **Limits.** Agents did the reading, the audits and the challenges, and no person has checked the verdicts. Treat the
  certainty grades as proposals. Most sources are preprints of the last months with one run per arm. Several choose their
  checkpoint on the test set. The studies closest to our size (0.5B to 2B) mostly test one side only.
- **Why it stopped.** The last round changed the verdict on H6 and added counterexamples on the loop, so the search is not
  exhausted. It stopped to spend the effort on the experiment, which was then stopped too. Not read, and next in line: Meta-Harness (2603.28052), HELIX
  (2608.13951) and Co-Harness (2607.22688).
