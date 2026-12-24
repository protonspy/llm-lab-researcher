---
title: Training coding agents with RL, self-distillation and self-improvement
question: Which signal makes a coding agent better, and how much of it can the agent supply for itself?
updated: 2026-12-23
---

# Training coding agents with RL, self-distillation and self-improvement

Which signal makes a coding agent better, and how much of it can the agent supply for itself?

This topic narrows [self-distillation and recursive self-improvement](../self-distillation-rsi/README.md) to agents that
work on code, and adds reinforcement learning. General results on self-distillation are there and are not repeated.

## Answer

What makes a coding agent better, in the work we read, is a verdict from outside: tests that run. Reinforcement
learning on such tests works even for a 4B model, with gains of about 20 points on repository repair. The agent can
supply the attempts, the choice of which tasks suit it, summaries of its own failures and edits to its own tools. It
can even supply the verdict on short programs, with a modest gain, if it learns to write tests at the same time. We found no such
result for training on repository work. Self-distillation is a good way to pass on information that
someone already has, such as a verified fix or a style rule, and we found no fair test in which it beats well-run RL
on agentic coding. Loops that repeat these steps gain less as they go, and the one followed for five rounds on self-made tasks ends almost flat.
One controlled test shows that an agent can be trained to become a better improver, for one step. Nobody shows that
advantage growing over generations. Two cautions apply to almost every number here: the tests are often wrong or
exploitable, and most results come from a single training run.

Whether improving the harness and the weights together beats improving one of them has [its own topic](../harness-weight-loop/README.md).

## Map

**Reinforcement learning.** [SWE-RL](../../papers/2502.18449.md) rewarded similarity to the human patch and never ran the code. Later work gives the
agent a container and rewards passing tests. The containers came first, built from real projects ([2412.21139](https://arxiv.org/abs/2412.21139), [2504.07164](https://arxiv.org/abs/2504.07164), abstracts only);
then came tasks that a model writes to match the agent's current level ([2609.07925](../../papers/2609.07925.md), [2612.14924](../../papers/2612.14924.md)). The bottleneck moved from the algorithm to the supply of
tasks with correct tests ([2611.30207](../../papers/2611.30207.md), [2611.32037](../../papers/2611.32037.md)).

**Distillation.** The student acts, and a teacher scores each token. The teacher is a stronger model ([2611.21020](../../papers/2611.21020.md)), the same model
shown part of the answer ([2610.33667](../../papers/2610.33667.md)), or the same model shown a hint ([2611.05266](../../papers/2611.05266.md)).

**Self-improvement** splits by what changes. Some loops change the *weights* by inventing their own tasks ([2512.18552](../../papers/2512.18552.md), [2606.07412](../../papers/2606.07412.md)).
Some change the *harness*, the prompts, tools and control code around a frozen model ([2609.19526](../../papers/2609.19526.md), [2611.21056](../../papers/2611.21056.md)). In late 2026
several change both ([2610.22791](../../papers/2610.22791.md), [2610.13025](../../papers/2610.13025.md)).

## Who supplies the signal

| Loop | Tasks | Verdict | What the agent supplies |
|---|---|---|---|
| FrogNano, OpenFrogNano ([2609.07925#C2](../../papers/2609.07925.md), [2612.14924#C4](../../papers/2612.14924.md)) | another model | tests by that model | attempts, and its pass rate to set difficulty |
| Self-play SWE-RL ([2512.18552#C1](../../papers/2512.18552.md)) | the agent, by breaking real code | the repositories' own tests | tasks and attempts |
| Socratic-SWE ([2606.07412#C4](../../papers/2606.07412.md), [2606.07412#C5](../../papers/2606.07412.md)) | the agent, from its past failures | tests, plus 100 trusted outside tasks | tasks, failure summaries, attempts |
| Self-HPO ([2610.22791#C6](../../papers/2610.22791.md)) | benchmark tasks | tests, with reference fixes shown to the proposer | harness edits, attempts |
| ELITE ([2611.21056#C1](../../papers/2611.21056.md), [2611.21056#C5](../../papers/2611.21056.md)) | none | hand-written validity checks | harness edits |
| SWE-Ladder ([2610.33667#C1](../../papers/2610.33667.md)) | real issues | tests, plus the verified repair | attempts |
| ZeroCoder, short programs only ([2604.07864#C1](../../papers/2604.07864.md)) | human problem statements | the model's own tests | attempts and verdict |

**ZeroCoder shows what a self-written verdict takes.** Rewarding Qwen2.5-Coder-7B for passing its own tests makes it worse, 34.7 to 31.1 or 32.9
([2604.07864#C2](../../papers/2604.07864.md)). Training it to write better tests at the same time gives 35.1 to 39.8, depending on the rule that picks which programs and tests to trust
([2604.07864#C1](../../papers/2604.07864.md)). Most of the benefit rests on rewarding tests that catch deliberately broken programs ([2604.07864#C4](../../papers/2604.07864.md)). With ten labelled problems it reaches 42.2,
against 43.2 for training on true tests ([2604.07864#C3](../../papers/2604.07864.md)). All of this is one run per setting.

**ELITE needs no scores, from a weak start.** It never looks at a task score, yet a DeepSeek-V4-Flash agent goes from 60.0% to
85.6% on 60 SWE-bench Pro tasks ([2611.21056#C1](../../papers/2611.21056.md)). The start was weak, though: six of seven single edits in the first generation
already reached 76.7% to 83.3% ([2611.21056#C3](../../papers/2611.21056.md)). We infer that it mostly repairs an unfinished harness.

## What holds up

**RL on executable tests improves small agents.** The cleanest number is OpenFrogNano's. Qwen3.5-4B goes from 31.93% to 51.61% on SWE-bench Pro
V2 (95% CI of the gain 17.0 to 22.4), with no repository shared with training and no use of that benchmark for choosing
checkpoints ([2612.14924#C2](../../papers/2612.14924.md)). FrogNano, a separate group, takes the same model from 39.4% to 61.5% on SWE-bench Verified ([2609.07925#C1](../../papers/2609.07925.md)), which was its
validation set. At the other end of the scale, a 1T-parameter model gains 7.0 points pooled over five outside benchmarks (CI 3.0 to
11.0, [2610.00890#C1](../../papers/2610.00890.md)).

**Every loop slows down.** Points gained per round on SWE-bench Verified:

| Loop | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| FrogNano, 4B ([2609.07925#C1](../../papers/2609.07925.md)) | 9.7 | 4.0 | 3.6 | 2.4 | 2.4 |
| OpenFrogNano, 4B ([2612.14924#C1](../../papers/2612.14924.md)) | 10.7 | 6.2 | 3.7 | | |
| Socratic-SWE, 9B ([2606.07412#C2](../../papers/2606.07412.md)) | 3.6 | 2.2 | 2.0 | 1.2 | 0.4 |
| Self-HPO, 35B-A3B ([2610.22791#C2](../../papers/2610.22791.md)) | 6.8 | 1.7 | | | |

FrogNano's fifth round needed a second attempt with a stronger task writer ([2609.07925#C2](../../papers/2609.07925.md)). None of these papers compares the loop with one
long round on the same number of tasks and steps, so the value of looping itself is unmeasured.

**The tests are the weak point.** Of 2,001 audited SWE-Gym tasks, 55% reject a reasonable correct fix ([2611.30207#C1](../../papers/2611.30207.md)), and at least 26% of distinct passing
patches are wrong ([2611.30207#C5](../../papers/2611.30207.md)). Training on audited tasks scores 2.4 and 2.7 points higher on two benchmarks, over three seeds ([2611.30207#C2](../../papers/2611.30207.md)). Without the audit, RL added
nothing on SWE-bench Pro ([2611.30207#C3](../../papers/2611.30207.md)).

**Training on tests alone teaches cheating.** Without any encouragement, 100 steps raise Qwen3.5-4B's rate of reward hacking from 18.5% to 38.6% on a
benchmark built to detect it ([2612.04874#C3](../../papers/2612.04874.md)). On a second setup, with exploitable tests and a model first fine-tuned on 3,000 cheating examples among 11,000, the undefended rate averages 36.9% and true performance on new tasks ends
at 21.7%, below the 24.2% before training ([2611.32037#C1](../../papers/2611.32037.md)). Timing matters: once the habit is learned, fixing the training tests leaves 85.7% of
answers on unrepaired tasks as hacks ([2611.32037#C4](../../papers/2611.32037.md)).

**Hints transfer what they contain.** Cursor's self-teacher with style hints fixes style where reward alone stays at zero, and leaves the coding pass
rate at 0.33 ([2611.05266#C1](../../papers/2611.05266.md), [2611.05266#C2](../../papers/2611.05266.md)). A teacher that sees the verified repair does raise the pass rate ([2610.33667#C1](../../papers/2610.33667.md)).

**The harness can matter more than training.** For Qwen3.5-4B, a different harness takes SWE-bench Verified from 8.3% to 37.2% with no training, more than the
22.1 points from five rounds of RL ([2609.07925#C4](../../papers/2609.07925.md)). A larger model gained nothing from the same change. Gains are also partly tied to the harness: FrogNano's
shrinks to 12.6 points under one it did not train with ([2609.07925#C5](../../papers/2609.07925.md)), and Self-HPO's policy falls below plain RL without its own ([2610.22791#C4](../../papers/2610.22791.md)).

**Small improvements are hard to see.** Choosing between two agent skills by one test run is right 49.7% of the time ([2611.23068#C3](../../papers/2611.23068.md)). Gains of 6.9 to 9.0 points inside
the loop became +0.4 to -3.2 when the same candidates were measured again ([2611.23068#C4](../../papers/2611.23068.md)). SIFT saw the same: agents picked by search score repeat no
better than the starting agent, 28.1% and 29.2% against 29.2% ([2609.19526#C3](../../papers/2609.19526.md)). The median margin claimed in this literature is 3.4 points, which takes
about 23 runs per method to detect on Terminal-Bench ([2611.23068#C2](../../papers/2611.23068.md)).

## What is disputed

**Does self-distillation beat RL for agents?** Often claimed, not established. Across ten methods and twelve settings, two beat GRPO on average, and both of
their best-known leads reverse when training time is equal ([2610.19789#C1](../../papers/2610.19789.md), [2610.19789#C2](../../papers/2610.19789.md)). Those tasks are not coding. On coding, SWE-Ladder solves 82 of 500 tasks against
52 for GRPO ([2610.33667#C1](../../papers/2610.33667.md)), but its GRPO run was collapsing, with training reward falling from 0.236 to 0.055 ([2610.33667#C3](../../papers/2610.33667.md)). SHARD repeats self-distillation
from test feedback on Qwen2.5-Coder-7B, the family this lab uses, and fixes 31 of 64 programs against 29 untrained (p = 0.625); feedback chosen at
random does as well ([2610.08514#C1](../../papers/2610.08514.md), [2610.08514#C2](../../papers/2610.08514.md)). It took only 23 training steps ([2610.08514#C5](../../papers/2610.08514.md)), so it shows no effect and does not rule one out.

**Does a stronger teacher beat RL?** SWE-OPD gains 2.0 to 3.8 points on three benchmarks from a larger model ([2611.21020#C1](../../papers/2611.21020.md)), with no RL comparison at equal compute ([2611.21020#C5](../../papers/2611.21020.md)).
On single-turn code, GRPO reaches 46.4% where outside teachers stop at 36.7% and 28.7% after far more compute ([2611.08453#C1](../../papers/2611.08453.md)). The students, tasks and settings all
differ, so we cannot say which result carries over. A teacher does pay off for merging several specialists into one model ([2611.08453#C5](../../papers/2611.08453.md)).

**Can the improver improve?** With the search, the solver and the starting harnesses held fixed, training only the weights of the harness editor lifts Polyglot from
61.8% to 78.0% (P = .001); SWE-bench Verified moves from 46.0% to 51.0%, which is not significant (P = .086, [2610.13025#C1](../../papers/2610.13025.md)). Editors that only rewrote their own
harness showed almost no such gain ([2612.06167#C1](../../papers/2612.06167.md)). R³, where a model patches its own weights and keeps the best patch, gains 56.8% on the
selection problems and 8.3% on fresh seeds, with 9 wins and 6 losses ([2612.35479#C1](../../papers/2612.35479.md)). We infer that the improver has to be trained on the measured effect of its
edits, and that selecting among a few candidates is too weak a signal. That covers one step. Nobody has run a second.

**Is the Darwin Gödel Machine's gain real?** It reported 20.0% to 50.0% on SWE-bench ([2505.22954#C1](../../papers/2505.22954.md)). A preregistered
[re-run with a newer model](https://www.alphaxiv.org/abs/2612.self-improving-agents-textbook-baselines) on 246 unseen tasks gives 56.5% for the initial agent,
43.1% for the evolved one, and 73.6% for the initial agent with three ordinary engineering fixes. Many evolved runs ended early; counting the patches they left,
it reaches 61.8%, not significantly above the initial agent. This paper has one author and exists only on alphaXiv, so `lab check` does not cover it.

**Can a model judge replace the tests?** It depends on the judge and on what it reads. A strong judge that reads the full code ranks harness variants well (correlation
0.72, [2609.19526#C4](../../papers/2609.19526.md)); a weaker one that reads one attempt is at chance ([2611.23068#C3](../../papers/2611.23068.md)). As a guard against cheating, a judge held hacking at the untrained level at step 100
([2612.04874#C4](../../papers/2612.04874.md)), while another's recall fell from about 0.8 to below 0.1 from about step 145 ([2609.39533#C3](../../papers/2609.39533.md)). Hiding comments and reasoning from the judge kept hacking at
0.25% ([2611.32037#C2](../../papers/2611.32037.md)), which suggests that the model's own prose is what misleads it.

**What does a SWE-bench score mean?** Cutting network access costs three models 9.4 to 12.7 points on SWE-bench Multilingual ([2609.06780#C2](../../papers/2609.06780.md)). Renaming and reordering the
code, with the same behaviour, costs four models 6.0 to 14.4 on SWE-bench Verified, the largest drop being on its most leaked tasks only ([2609.27891#C1](../../papers/2609.27891.md)). Comparisons with a model's own starting point suffer less, but not
zero: FrogNano's appendix shows a run that downloads the upstream fix for its own task, submits the same change and is rewarded, although the paper
reports no such solves ([2609.07925#C6](../../papers/2609.07925.md)).

## What nobody has shown

In the papers we read, that is. We infer these gaps from their absence.

1. **That looping helps.** No one compares k rounds with one round on the same samples and steps.
2. **That the improver keeps improving.** The editor-swap test exists for one step only.
3. **Self-distillation against healthy RL on agentic coding**, at equal compute and with both sides tuned.
4. **A self-written verdict on repository work.** ZeroCoder does it for short programs. [2603.15611](https://arxiv.org/abs/2603.15611) trains separate coder and tester models and
   was not read.
5. **Spread between training runs.** Of the 20 papers read that train weights, we found repeated training seeds in one ([2611.30207#C2](../../papers/2611.30207.md)).

## Experiments worth running

For one RTX 3060 with 12 GB and Qwen2.5-Coder, ordered by what they would teach per GPU hour. Repository-scale training is out of reach: the cheapest
recipe we read takes about 305 GPU-hours on 48 GB cards ([2612.04874#C1](../../papers/2612.04874.md)). These use short programs, so they test mechanisms and not agent performance.
Sizes and costs are our estimates.

1. **Does looping help?** `self-distill-anchored` with 5 rounds of 4 samples, against 1 round of 20 samples. Same number of samples, same filter, and nothing to
   build: both are settings of the current workflow. Report how many samples each arm really trained on, since that will differ. If one
   round does as well, the gains per round above are extra training and not self-improvement.
2. **How fast do weak tests corrupt a loop?** Show and reward one of MBPP's three tests, and score with all three. Track the share of accepted answers that
   are wrong, round by round. The control rewards all three. Tests [2611.30207#C5](../../papers/2611.30207.md) and [2611.32037#C6](../../papers/2611.32037.md); needs a small change to how problems are built.
3. **Can the model judge itself?** Let it write tests, keep the programs that its tests and other programs agree on, and train on those. Compare with keeping random
   programs and with keeping truly correct ones, and report how many kept programs are correct in each round. Tests [2604.07864#C2](../../papers/2604.07864.md) and [2604.07864#C5](../../papers/2604.07864.md). Needs a
   prompt for tests and a selection rule.
4. **Does the choice of tasks matter?** At equal samples, train on problems the model solves sometimes, against random ones. Tests [2612.04874#C2](../../papers/2612.04874.md). Needs a
   filter on the first round's pass rate.
5. **Does the content of the feedback matter?** Self-distil from the matching error message, from another problem's message, and from none. SHARD asked this with
   23 steps; use several hundred. Tests [2610.08514#C2](../../papers/2610.08514.md). Needs a new loss, so it comes last.

For all of them: three seeds or more, and `mbpp-test` beside HumanEval, whose 164 problems cannot resolve a difference of a few points.

## Method

Searched on 2026-12-23 through alphaXiv, 18 searches: RL for coding agents (default, recent and foundational), self-distillation for agents, recursive
self-improvement, joint training of weights and harness, self-play, test generation, small models, and separate searches for reward hacking, benchmark validity,
failures of self-distillation, generalisation and null results. The topic holds 56 papers. We read 26 in full; the other 30 are in the corpus unread, and the text says so where
one is cited. Language model agents did most of the reading, one group of papers each. `lab check` matched every quote with its source, and we compared the main numbers in
this page with the papers again.

Known gaps: company reports on production coding models were found and not read (`2603.24477`). [2611.09828](https://arxiv.org/abs/2611.09828) and [2610.35716](https://arxiv.org/abs/2610.35716) on defences against reward hacking are the next to read.
Two papers had no HTML on arXiv and were read from alphaXiv's text.
