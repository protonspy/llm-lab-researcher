---
title: Training a small model that improves its own harness and weights
question: When a small model improves both its harness and its weights, which of the two carries the gain, and does doing both in a loop beat the same budget spent on one?
updated: 2026-12-23
hypotheses:
  - id: H1
    says: Harness and weights fix different failures, so their gains add up.
    rivals: [H2, H7]
    predicts: The harness adds as much on trained weights as on the original ones, and both together beat the better of the two at equal samples.
    for: ["2610.10426#C4", "2610.11655#C1", "2612.30014#C1", "2609.00196#C1", "2610.22791#C1", "2612.06756#C4"]
    against: ["2605.08741#C1", "2606.25447#C1", "2611.11499#C2", "2611.11499#C3", "2610.11655#C2", "2612.25716#C2", "2608.02276#C1"]
    challenged: 2026-12-23
    verdict: disputed
  - id: H2
    says: Harness and weights are substitutes. Training absorbs what the harness supplied.
    rivals: [H1, H7]
    predicts: After training on what the harness produced, the model with a plain prompt reaches the score of the original model with the harness, and the harness then adds much less than before.
    for: ["2605.08741#C1", "2610.11655#C2", "2606.25447#C1", "2611.11499#C3", "2609.24974#C1"]
    against: ["2609.24974#C3", "2610.11655#C3", "2605.08741#C2", "2610.10426#C4", "2610.22791#C4"]
    challenged: 2026-12-23
    verdict: disputed
  - id: H3
    says: A small model cannot write a better harness for itself. Split from H7 on 2026-12-23, because the challenge showed that the two need different evidence; the wording is that of the first version.
    rivals: [H6]
    predicts: On problems not used for selection, edits written by the model after seeing its failures do no better than edits written blind, and neither beats the starting harness given the same number of samples.
    for: ["2612.28037#C1", "2609.35738#C1", "2610.11655#C5", "2612.25716#C3"]
    against: ["2609.35738#C3"]
    challenged: 2026-12-23
    verdict: disputed
  - id: H4
    says: Learning from failures matters, so reinforcement learning beats training on verified successes at equal samples.
    rivals: [H5]
    predicts: At the same prompts, samples and reward, GRPO beats fine-tuning on the passing samples, also when both are sampled at their own best temperature.
    for: ["2505.13697#C1", "2610.25812#C1", "2610.07405#C1", "2504.11343#C2", "2611.38446#C3"]
    against: ["2611.35651#C1", "2612.08936#C1", "2504.11343#C1", "2505.13697#C2", "2612.25716#C6"]
    challenged: 2026-12-23
    verdict: disputed
  - id: H5
    says: At this size every method mostly sharpens the model, making likely answers likelier.
    rivals: [H4]
    predicts: The gain shrinks to near zero against the original model at its own best temperature, and problems solved at least once in many samples do not increase.
    for: ["2611.37158#C1", "2611.37158#C2", "2612.00364#C4", "2610.25812#C3", "2610.34894#C4", "2610.07405#C4"]
    against: ["2612.19439#C3", "2612.19439#C6", "2612.00364#C3", "2611.37158#C3", "2610.34894#C3", "2609.39321#C1"]
    challenged: 2026-12-23
    verdict: disputed
  - id: H6
    says: A better model is also a better improver, so the loop is recursive.
    rivals: [H3]
    predicts: With the solver held fixed, harness edits proposed by the trained model beat those proposed by the original one.
    for: ["2609.35738#C1", "2610.13025#C1", "2608.06301#C1", "2608.06301#C2"]
    against: ["2610.22791#C3", "2612.14010#C1", "2612.16674#C7", "2605.30621#C1"]
    challenged: 2026-12-23
    verdict: disputed
  - id: H7
    says: What a harness adds is mostly more samples and lucky selection.
    rivals: [H1, H2]
    predicts: Given the same number of samples and the same way of choosing, the starting harness does as well as the evolved one on problems not used for selection.
    for: ["2607.12227#C1", "2607.12227#C2", "2612.06756#C7", "2610.04433#C5", "2610.10426#C6", "2610.27889#C2", "2610.22466#C4"]
    against: ["2610.22466#C1", "2611.11342#C1", "2610.11655#C1", "2609.00196#C1"]
    challenged: 2026-12-23
    verdict: disputed
---

# Training a small model that improves its own harness and weights

When a small model improves both its harness and its weights, which of the two carries the gain, and does doing both in a
loop beat the same budget spent on one? The harness is everything around the model: the prompt, tools and scaffold code,
retries, and the choice between answers.

## Answer

Neither side carries the gain in general, and a loop is not better by itself. Which side carries more follows what the
starting harness lacks and how strong the training is. When a harness only supplies something that the weights can learn,
training makes it redundant: a fixed harness that added 5 to 49 points before training added nothing afterwards
([2605.08741#C1](../../papers/2605.08741.md)). When it supplies something else, the gains can add up, in the same study and
with the same recipe ([2610.11655#C1](../../papers/2610.11655.md), [2610.11655#C2](../../papers/2610.11655.md)). One study
gives a loop and each side alone the same rollouts per round, and there the loop wins, by 4 to 18 points over the better
side at 9B ([2612.30014#C1](../../papers/2612.30014.md)). It is not a rule: plain joint training ends level with training
the weights alone in three other studies ([2611.11499#C2](../../papers/2611.11499.md),
[2612.36154#C2](../../papers/2612.36154.md), [2610.36469#C3](../../papers/2610.36469.md)), and in a fourth the way tasks are
shared between the two sides moves the result from 26.9 to 44.6 ([2612.06756#C3](../../papers/2612.06756.md)). No study at
2B or below matches the total budget. That such a loop makes the model better at improving itself, round after round, has
not been shown by anyone we read. Our own test on a 0.5B model is described [below](#our-experiment).

## Hypotheses

**H1, the gains add up: disputed. Certainty low.** Whether they do changes with the task inside a single study. On planning,
the 4B model goes from 0.164 to 0.297 with the evolved harness, 0.290 with trained weights and 0.379 with both
([2610.11655#C1](../../papers/2610.11655.md)), while the 9B model gets 0.442, 0.454 and 0.449 from the same recipe
([2610.11655#C2](../../papers/2610.11655.md)). With separately trained harness editors, the edited harness is worth 12.8
points to fine-tuned weights on ALFWorld and 0.4 on WebShop ([2608.02276#C1](../../papers/2608.02276.md)). The one exact
addition, 78, 82, 82 and 86 of 102 tasks, has one evaluation per cell and a spread of about 2 tasks
([2610.10426#C4](../../papers/2610.10426.md)). *Strongest attack:* a harness that helped the original weights was repeatedly
worth nothing, or did harm, on trained ones ([2605.08741#C1](../../papers/2605.08741.md),
[2606.25447#C1](../../papers/2606.25447.md), [2612.25716#C2](../../papers/2612.25716.md)). H1 does not survive that as a
general rule.

**H2, substitutes: disputed. Certainty moderate that a harness often loses value after training, low that absorption is the
reason.** After Qwen3-8B was trained on what its harness produced, putting the harness back added nothing on three tasks
where it had added 4.9 to 49.0 points ([2605.08741#C1](../../papers/2605.08741.md)). *Strongest attack:* the value also
disappears when the model never saw the harness, from 21.6 points to about zero
([2606.25447#C1](../../papers/2606.25447.md)), and training without any harness can pass the original model with it
([2605.08741#C2](../../papers/2605.08741.md)). A better model leaves less to gain, so the loss alone proves nothing. The
first prediction also fails outright in places. On USPTO, training on the harness's own trajectories left the model at the
untrained 12.0% ([2609.24974#C3](../../papers/2609.24974.md)). And a policy trained by RL inside its harness lost 5.1 points
without it ([2610.22791#C4](../../papers/2610.22791.md)). We found no study that trains to the same plain score with and
without the harness and then compares.

**H3, a small model cannot write a better harness for itself: disputed. Certainty low, from three studies that differ in
what is written.** Prose fails. Six models of 0.8B to 1.7B wrote notes for themselves over 1,200 tasks with perfect feedback
and gained nothing measurable ([2612.28037#C1](../../papers/2612.28037.md)). Code that is kept only when it scores better
can work. An untrained 4B model that edits its own harness code five times reaches 0.593 on held-out questions in the
standard format; the start is only drawn in a figure, at about 0.48 on the 15 unseen families, where five rounds end at
about 0.68. A single edit by the same model scores below the unedited harness on average
([2609.35738#C3](../../papers/2609.35738.md), [2609.35738#C1](../../papers/2609.35738.md)). So "cannot" is refuted at 4B.
*What is missing:* that study matches neither samples nor a blind writer, and one fixed Python tool does better than a
single trained edit ([2609.35738#C2](../../papers/2609.35738.md)). We infer that the check does the work and not the
writing.

**H4, failures matter: disputed. Certainty moderate that there is no general winner.** GRPO leads training on passing
samples by 2.6 to 4.7 points in four models of 0.5B to 3B on GSM8K ([2505.13697#C1](../../papers/2505.13697.md)) and by 5.8
points in a 1.5B model ([2610.07405#C1](../../papers/2610.07405.md)). On Countdown the order depends on the model
([2505.13697#C2](../../papers/2505.13697.md)). In code repair with 400 samples, passing samples win in three of three models
([2611.35651#C1](../../papers/2611.35651.md)), where 78 to 98% of the GRPO updates had equal rewards and therefore no
gradient ([2611.35651#C2](../../papers/2611.35651.md)). *Strongest attack:* the largest leads of GRPO are over samples drawn
once, before training ([2610.25812#C1](../../papers/2610.25812.md)). With fresh samples and a clipped weight the gap was 0.2
to 0.8 points in one study ([2504.11343#C1](../../papers/2504.11343.md)), and nothing in another with one run per arm
([2612.08936#C1](../../papers/2612.08936.md)). We infer that failures help where a group of answers has both kinds.

**H5, only sharpening: disputed. Certainty moderate for short training on familiar mathematics, low elsewhere.** On MATH-500
a 1.5B model sampled at 0.6 already equals its GRPO version sampled at 1.0 ([2611.37158#C1](../../papers/2611.37158.md)),
and a vote over 16 of its answers beats one answer of the trained model, which solves no more problems in 16 tries
([2611.37158#C2](../../papers/2611.37158.md)). Much of what is left can be form. In twenty released pairs, 82% of the change
at tight token budgets is finishing in time ([2610.34894#C1](../../papers/2610.34894.md)). *Strongest attack:* on Countdown
both predictions fail for a 0.6B model. No prompt or temperature recovers the gain
([2612.19439#C6](../../papers/2612.19439.md)), and at 2,048 samples it solves 75 problems that the original never does and
loses 10, against a noise floor of 21.5 ([2612.19439#C3](../../papers/2612.19439.md)). "Every method" is therefore wrong,
and "mostly, in short runs" is what survives.

**H6, a better model is a better improver: disputed. Certainty moderate for one step of training on edits, none for
recursion.** Three cases have to be kept apart. *A writer trained to write edits* gets better at it: a single edit of a 4B
model goes from 0.32 to 0.62 on unseen families ([2609.35738#C1](../../papers/2609.35738.md)), and training a 27B editor
lifts held-out Polyglot from 61.8 to 78.0% with everything else fixed ([2610.13025#C1](../../papers/2610.13025.md)). *A
generally stronger model* writes better harnesses from a weak start ([2608.06301#C1](../../papers/2608.06301.md),
[2608.06301#C2](../../papers/2608.06301.md)), and all writers add less, on average, to a better one
([2608.06301#C3](../../papers/2608.06301.md)). *A writer trained only to solve tasks*, which is what the loop needs, has not
been tested. The one trace is a hint against: the trained policy's harness was worth 64.5% to the original policy, and the
first one 64.3% ([2610.22791#C3](../../papers/2610.22791.md)). *Strongest attack, on "recursive":* later improvers beat the
first in 18 of 40 cases and lose in 18 ([2612.14010#C1](../../papers/2612.14010.md)). Gains shrink from round to round in
two loops ([2610.22791#C2](../../papers/2610.22791.md), [2612.06756#C5](../../papers/2612.06756.md)), though the second also
lowers its learning rate on the way. Whether the best known positive case speeds up as it goes is open, since the one test
of it could not tell a strong model from a weak one ([2612.16674#C4](../../papers/2612.16674.md)).

**H7, more samples and lucky selection: disputed. Certainty moderate that selection flatters a harness, low on how much is
left.** A harness evolved by frontier models on 45 tasks gave exactly nothing on 34 others
([2607.12227#C1](../../papers/2607.12227.md)), and with five tries a task plain retries solved more than an evolved harness,
82.0 against 79.0% ([2607.12227#C2](../../papers/2607.12227.md)). For a 35B model, harness search ended level with the same
rollouts spent on sampling and refining on three of four benchmarks ([2612.06756#C7](../../papers/2612.06756.md)). Of 17
edits that had won their search, 9 helped on the next split ([2610.10426#C6](../../papers/2610.10426.md)). Simply running a
failed task again gives 0.585, and the fix that the failures suggested 0.634 ([2610.04433#C5](../../papers/2610.04433.md)).
*Strongest attack:* extra compute explains only 14% of significant search gains on average, and shortcuts in the benchmark
54% ([2610.22466#C1](../../papers/2610.22466.md)), so what misleads is mostly neither samples nor luck. And edits written
after seeing failures beat the same search without them by 4.0 points ([2611.11342#C1](../../papers/2611.11342.md)). That
gain did not show in full conversations ([2611.11342#C3](../../papers/2611.11342.md)).

**If all of them were false**, trained weights with a plain prompt would stay below the original with the harness, the value
of a harness would change sign with how well it fits the weights and not with how much was trained, and the order of steps
would matter. Much of the evidence looks like that. One harness cost 4.0 points on the solver it was written with and 17.0
on the next stage's solver ([2611.11499#C4](../../papers/2611.11499.md)), and a policy moved to an interface with a higher
ceiling fell from 85.05 to 72.90% until it was trained there ([2610.37255#C2](../../papers/2610.37255.md)). This points to
an eighth explanation, **fit**: what a harness adds depends on which failures it mends and on whether the weights were
trained inside it. We wrote it after the reading, so nothing above counts as support.

## Map

- **Search over harnesses, weights frozen.** A model reads its failures and rewrites its scaffold
  ([2603.19461](../../papers/2603.19461.md), [2607.12227](../../papers/2607.12227.md)). The re-evaluations ask what is left
  against retries, on other tasks and with more attempts ([2610.27889](../../papers/2610.27889.md),
  [2610.22466](../../papers/2610.22466.md), [2610.04433](../../papers/2610.04433.md)).
- **From harness to weights.** The harness produces better answers than the model alone, and the model is trained on them,
  which is self-distillation with the harness as teacher ([2605.08741](../../papers/2605.08741.md),
  [2609.24974](../../papers/2609.24974.md)).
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

- **A fixed harness is worth less after training, or nothing.** Found with 3B to 9B models by separate groups, for harnesses
  the model was trained on and for those it never saw ([2605.08741#C1](../../papers/2605.08741.md),
  [2606.25447#C1](../../papers/2606.25447.md), [2611.11499#C3](../../papers/2611.11499.md),
  [2609.00196#C3](../../papers/2609.00196.md)). One short update left it unchanged
  ([2610.10426#C4](../../papers/2610.10426.md)).
- **Asking again beats showing a small model its failed program.** At 1.5B and 3B by 6.1 and 6.9 points
  ([2607.26117#C2](../../papers/2607.26117.md)), and at 0.5B to 1.5B on tasks failed eight times, 26 solved against 8
  ([2606.31511#C1](../../papers/2606.31511.md)).
- **An edit must be tested before it is kept.** Unchecked edits lose tasks ([2612.25716#C4](../../papers/2612.25716.md)),
  and the average edit of an untrained 4B model is worse than none ([2609.35738#C1](../../papers/2609.35738.md)).
- **Scores on the tasks used for the search overstate the gain** ([2612.14010#C2](../../papers/2612.14010.md),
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
  one light round. The answer follows the strength of each arm.
- **Do more problems become solvable?** Coverage grows with full post-training of 3B to 4B models
  ([2610.01509#C2](../../papers/2610.01509.md)) and shrinks when a 4B model gets GRPO on top
  ([2609.39321#C3](../../papers/2609.39321.md)). Starting point and budget differ.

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

[harness-and-weights-05b](../../../experiments/harness-and-weights-05b/README.md) tests H1 to H6 with
Qwen2.5-Coder-0.5B-Instruct on short Python problems, at equal samples and with three seeds. It is running, and its result
will be added here. One finding of its first pilot already matters for reading this literature. Training seemed to add 25.9
points on development problems. The original model often failed because it copied type hints without importing their names,
or added wrong tests of its own. With both mended by a few lines of code, on both sides, 6.0 points were left (one seed, 95%
interval 1.2 to 10.6). We infer that a gain from training a small model should not be read as better reasoning before the
original model has been given the obvious harness.

## Experiments worth running

1. **Trained inside against trained outside.** Train to the same score with and without the harness, then test each model
   both ways. This separates absorption (H2) from having less left to gain. The arm `grpo-mended` above is a first version.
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
  failures and null results as an angle of their own. The challengers ran about 20 more. The topic holds 50 papers, of which
  40 were read in full or nearly so. The others were filed and not read, among them the origin of GRPO, 2402.03300.
- **Reading and audit.** Every note was audited against the paper by an agent that did not write it. Of 237 claims, 112 were
  narrowed, mostly because they reached further than the paper or let an average hide a split. The relations between claims
  were audited too, and 19 of 48 were changed or removed.
- **Challenge.** Four challengers, one or two hypotheses each, were not told which answer we expected. They brought in 20
  papers, and those changed the answer: before them, "a loop beats either side alone" had no counterexample at a matched
  budget in the base.
- **Limits.** Agents did the reading, the audits and the challenges, and no person has checked the verdicts. Treat the
  certainty grades as proposals. Most sources are preprints of the last months with one run per arm. Several choose their
  checkpoint on the test set. The studies closest to our size (0.5B to 2B) mostly test one side only.
- **Why it stopped.** The last round changed the verdict on H6 and added counterexamples on the loop, so the search is not
  exhausted. It stopped to spend the effort on the experiment. Not read, and next in line: Meta-Harness (2603.28052), HELIX
  (2608.13951) and Co-Harness (2607.22688).
