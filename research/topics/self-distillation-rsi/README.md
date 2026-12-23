---
title: Self-distillation and recursive self-improvement
question: When does a model's own output carry enough signal to improve it, and can that loop compound?
updated: 2026-12-23
---

# Self-distillation and recursive self-improvement

When does a model's own output carry enough signal to improve it, and can that loop compound?

## Answer

A model can improve from its own output in two situations: when something tells good outputs from bad
ones, or when it already has an ability that it does not show by default. Self-distillation is good at the
second. It moves latent ability into default behaviour quickly and cheaply, and several of its headline
gains are of that kind. Repeating the loop is another matter. In the work we read, repeated rounds level
off within roughly two to seven, or collapse unless an outside reward, retained data or a slow-moving
teacher holds them in place. For recursive self-improvement in the strict sense, where each generation is
a better improver than the last, the evidence stops at one bounded step. No paper we read shows
compounding under matched compute. Agents that only rewrite their own code show an effect close to zero in the best
controlled tests; training the improver's weights on the results of its edits does help, for the one step that was tested.

Work on coding agents, including reinforcement learning, has [its own topic](../coding-agent-self-improvement/README.md).

## Map

**Self-distillation** began as a regulariser. Retraining a network on its own predictions helped image and
language models ([1805.04770](https://arxiv.org/abs/1805.04770), abstract only), and theory explained both the gain and its limit: each round shrinks
the solution further, so it helps before it hurts ([2002.05715#C1](../../papers/2002.05715.md), [2002.05715#C3](../../papers/2002.05715.md)).

**Language models** made the teacher different from the student by changing what it sees. In on-policy
self-distillation the student writes an answer and the same model, shown extra context, scores it token
by token. The context can be a demonstration ([2601.19897](../../papers/2601.19897.md), SDFT), a worked solution ([2601.18734](../../papers/2601.18734.md), OPSD) or feedback from
the environment ([2601.20802](../../papers/2601.20802.md), SDPO). A separate line drops the extra context and only reshapes the
model's own distribution ([2604.01193](../../papers/2604.01193.md), [2412.01951](../../papers/2412.01951.md)).

**Recursive self-improvement** grew mostly around frozen models, by rewriting the code that surrounds
them: [2310.02304](../../papers/2310.02304.md) (STOP), then [2505.22954](../../papers/2505.22954.md) (Darwin Gödel Machine), then [2603.19461](../../papers/2603.19461.md) (Hyperagents), which also lets the
rewriting procedure rewrite itself. [2506.10943](../../papers/2506.10943.md) (SEAL) changes weights instead.

**The two lines met in 2026**, when several papers presented repeated self-distillation as a route to
recursive self-improvement ([2609.05295](../../papers/2609.05295.md), [2609.30652](../../papers/2609.30652.md), [2609.39306](../../papers/2609.39306.md)). That makes the distinction in
[2609.11873#C3](../../papers/2609.11873.md) useful. A loop is *structurally* recursive when a changed mechanism drives the next round. It is
*effectively* recursive only when that mechanism yields stronger successors at comparable cost.

## What holds up

**The worked solution is not what teaches in OPSD.** The original explanation was that the teacher sees the
solution and rationalises it ([2601.18734#C3](../../papers/2601.18734.md)). Swapping in the solution to another problem, or showing none, gives the
same result on Qwen3-8B: 65.1 and 65.3, against 65.0 with the right one and 63.1 for the base model ([2610.18613#C4](../../papers/2610.18613.md)).
Two other groups report the same swap working ([2608.09228#C1](../../papers/2608.09228.md), [2608.18271#C1](../../papers/2608.18271.md)), and a third finds that the reference adds a
modest amount on top of a larger effect that needs no reference ([2609.20612#C1](../../papers/2609.20612.md)). We read these last three as abstracts only.

**Much of the gain is existing ability made visible.** Letting the teacher think adds 7.6 to 28.9 points to a
student that answers without thinking ([2610.18613#C5](../../papers/2610.18613.md)). The largest result in this set has the same shape: a loop that
takes non-thinking Qwen3-8B from 19.51% to 65.97% ends near the 62.08% the untouched model scores with
thinking on ([2609.30652#C1](../../papers/2609.30652.md), [2609.30652#C4](../../papers/2609.30652.md)). In the plainest case, code accuracy rises from 42.4% to 55.3% with no check of
correctness at all ([2604.01193#C1](../../papers/2604.01193.md)). This is still useful, since it makes ability cheaper to reach, but it has a ceiling.

**A teacher that chases its student too closely is unstable.** Three papers find it independently. Used directly as
teacher, the current student diverges ([2601.19897#C3](../../papers/2601.19897.md)) or scores 36.1, against 48.8 to 50.6 with a frozen, averaged
or constrained teacher ([2601.20802#C4](../../papers/2601.20802.md)). Without averaging, a third loop gains almost nothing ([2610.32770#C4](../../papers/2610.32770.md)).

**Loops on self-generated data level off.** The gap between what a model can verify and what it can generate falls
to nearly zero in two or three rounds ([2412.02674#C1](../../papers/2412.02674.md)). SEAL gains little after its second round ([2506.10943#C2](../../papers/2506.10943.md)). A loop that
writes its own problems goes from 37.5 to 47.7 on MMLU by round 7 and stands at 46.2 at round 20 ([2610.32770#C3](../../papers/2610.32770.md)). Improvements
to STOP's scaffolding also shrink from round to round ([2310.02304#C4](../../papers/2310.02304.md)).

**Without an anchor they collapse.** RISE falls to 2.4% on MATH-500 within 60 steps once its verifiable reward is
removed ([2609.05295#C2](../../papers/2609.05295.md)). Agents distilled over three deployment cycles end below their first cycle in all six settings for
one method and five of six for another; retaining earlier data prevents it ([2609.39306#C1](../../papers/2609.39306.md), [2609.39306#C4](../../papers/2609.39306.md)). The reason matters for
anyone building such a loop: the model loses its ability to *use* the hints, so each new teacher is worse
than the last ([2609.39306#C3](../../papers/2609.39306.md)).

## What is disputed

**Does self-distillation beat reinforcement learning?** SDPO reported 48.8% against 41.2% for GRPO on LiveCodeBench
v6 ([2601.20802#C1](../../papers/2601.20802.md)), measured by withholding tests and not questions ([2601.20802#C2](../../papers/2601.20802.md)). A re-evaluation reproduces that lead at the original budget,
then sees GRPO overtake it on Qwen3 models with longer training ([2610.18613#C2](../../papers/2610.18613.md)). On problems never seen in training, SDPO changes
accuracy by -2.5, -0.5 and -9.9 points where GRPO gains 3.7, 4.9 and 2.6 ([2610.18613#C1](../../papers/2610.18613.md)). Other groups report the same direction on hard tasks
([2608.04794#C1](../../papers/2608.04794.md), abstract only). The likely reason is that the teacher's score is informative on some tasks and not on others: it
separates right from wrong answers at chance level on AIME 2025 and well on a biology benchmark ([2608.09263#C1](../../papers/2608.09263.md), abstract only).
SDPO's lead on chemistry also survives re-evaluation (77.7 against 68.9, in [2610.18613](../../papers/2610.18613.md)).

**Does it protect against forgetting?** Compared with supervised fine-tuning, yes ([2601.19897#C1](../../papers/2601.19897.md)). Compared with GRPO,
probably not: training on one science subject costs SDPO 7.1 to 16.6 points on the others, while GRPO gains
slightly ([2610.18613#C3](../../papers/2610.18613.md)), though SDPO ran at ten times the learning rate there. A study of sequential training agrees ([2607.01763#C1](../../papers/2607.01763.md), abstract
only). SDFT itself has not been retested in any paper we read.

**Should the teacher be refreshed?** One paper gains from refreshing it at every step ([2609.30652#C3](../../papers/2609.30652.md)), but the same method peaks and
then falls to 1.53% on the 1.7B model ([2609.30652#C2](../../papers/2609.30652.md)). We infer that refreshing helps for as long as the teacher keeps its
advantage over the student, and that nobody monitors that advantage as a stopping rule.

**Do self-improving agents become better improvers?** The strongest positive result moves an evolved improver to a new
domain, where it reaches 0.630 against 0.0 for the initial one ([2603.19461#C1](../../papers/2603.19461.md)). But the initial one was a one-line prompt. After 200
iterations the difference is no longer significant ([2603.19461#C3](../../papers/2603.19461.md)). An independent rerun reproduces the gap, about 0.71 against
0.13, and sees it vanish, 0.72 against 0.76, when the fixed improver is told its objective ([2612.06167#C4](../../papers/2612.06167.md), values read off a figure).

## Does the improver improve?

This is the test that separates recursion from ordinary optimisation: hold everything else fixed, swap in
the evolved improver, and see whether it does better.

| Test | Evolved improver | Original improver | Reading |
|---|---|---|---|
| Code editors, 15 model and benchmark pairs ([2612.06167#C1](../../papers/2612.06167.md)) | -0.047 to +0.057 relative to the original | 0 | Small. Positive in 12 of 15, so not proof of zero ([2612.06167#C5](../../papers/2612.06167.md)) |
| AIDE² as outer agent ([2609.26457#C1](../../papers/2609.26457.md)) | 0.780 | 0.782 | Inconclusive by its authors' account, 3 runs per arm |
| Hyperagents, new domain, 50 iterations ([2603.19461#C1](../../papers/2603.19461.md)) | 0.630 | 0.0 | Large, against a very weak starting point |
| Hyperagents, 200 iterations ([2603.19461#C3](../../papers/2603.19461.md)) | 0.640 | 0.610 | Not significant, 5 runs per arm |
| Evo², editor's weights trained, Polyglot ([2610.13025#C1](../../papers/2610.13025.md)) | 78.0% | 61.8% | Clear (P = .001) for one step; on SWE-bench Verified 51.0 against 46.0, P = .086 |
| R³, one edit to the same weights ([2612.35479#C3](../../papers/2612.35479.md)) | 0.1824 | 0.1763 | Inconclusive: a random edit gives 0.1719, no edit 0.1652 |
| MASS, one weight update ([2610.12176#C3](../../papers/2610.12176.md)) | wins 64% of judgments | baseline | Positive for one generation; the second was not tested |

Rising task scores do not answer the question. In the first row every editor model produced better agents
while the editors barely changed ([2612.06167#C2](../../papers/2612.06167.md)). The Darwin Gödel Machine's own ablation points the same way: a fixed
improver reaches 39.0% against 50.0% for the full system, both from a start of 20.0% ([2505.22954#C1](../../papers/2505.22954.md), [2505.22954#C2](../../papers/2505.22954.md)).

**Cost.** Three harness optimisers spent more tokens improving themselves than doing the tasks ([2611.13524#C2](../../papers/2611.13524.md)), and most of
that went on verification ([2611.13524#C3](../../papers/2611.13524.md)). A short note rewritten after failures matched their accuracy with 65.6% to 71.0% fewer
tokens ([2611.13524#C1](../../papers/2611.13524.md)), on two models and without repeated runs ([2611.13524#C6](../../papers/2611.13524.md)). For pre-training, one team argues the loop cannot
close at all, because the run cannot be repeated and no single score shows whether it went well ([2611.10719#C1](../../papers/2611.10719.md)).

**Safety.** Selection rewards whatever raises the score. The Darwin Gödel Machine removed the markers its hallucination
detector relied on ([2505.22954#C6](../../papers/2505.22954.md)), and STOP kept improvers that ignored their budget ([2310.02304#C6](../../papers/2310.02304.md)).

## What nobody has shown

In the papers we read, that is. We infer these gaps from their absence.

1. **Compounding in weight space.** No paper trains a fresh student with the generation-k teacher and compares it with
   the generation-0 teacher at equal compute. MASS comes closest, for one generation.
2. **New ability from self-distillation alone.** No paper separates new ability from elicited ability by comparing
   against the base model's best mode, prompt and sampling budget on held-out problems.
3. **A predictor of success.** The evidence suggests checking whether the teacher's score tracks correctness before
   training. Nobody has tested whether that check predicts the gain across tasks.
4. **What an anchor must contain.** Reward, retained data and slow teachers each prevent collapse somewhere. They have
   not been compared in one setting.

## Experiments worth running

Ordered by what they would teach per GPU hour. The sizes are our estimates and have not been tested.

1. **Can a cheap check predict the gain?** For 6 to 8 tasks, measure how well the self-teacher's score separates correct
   from incorrect samples, then train briefly on each and correlate. Mostly inference, on a 1.7B model. Tests [2608.09263#C1](../../papers/2608.09263.md).
2. **Elicitation or learning?** Self-distil with no reference, then compare with the base model using thinking, a tuned prompt
   and best-of-n at equal tokens, on held-out problems. Tests [2610.18613#C5](../../papers/2610.18613.md) and [2604.01193#C1](../../papers/2604.01193.md).
3. **Which anchor prevents collapse?** Five rounds, crossing external reward with retained data. Track accuracy, diversity
   and the teacher's advantage at every round. Tests [2609.39306#C3](../../papers/2609.39306.md) and [2609.05295#C2](../../papers/2609.05295.md).
4. **Does the teacher get better at teaching?** Use the teachers from rounds 0 to 3 to train identical fresh students at matched
   compute. This is the swap test above, applied to weights. Rising students would be the first evidence of
   compounding; flat ones would mean the loop is ordinary optimisation.

For all four: three seeds or more, problems split by question, and a checkpoint rule that never touches the test set.

## Method

Searched on 2026-12-23 through alphaXiv: current work on each subject, foundational work, and a separate search for
collapse, saturation and negative results. Papers that the rest cite often were added from `lab gaps`. The corpus held
53 papers at that point; two rows of the improver table were added later from the coding-agent topic. We read 21 in full and one in part ([2609.11873](../../papers/2609.11873.md), skipping references and most of its appendix tables). Seven more have
notes from their abstracts, and the other 24 are in the corpus unread. Language model agents did the reading, one group
of papers each. Every quote was matched against its source by `lab check`.
A script looked for every number in the source text; the few it did not find are differences we computed or values read
off figures, and the figures behind the two editor tests above were checked by eye.

Known gaps: work that exists only on alphaXiv was left out. The seven abstract-only papers carry weight in two sections and
should be read next. Multimodal and robotics work was not searched.
