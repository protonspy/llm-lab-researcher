---
title: Self-distillation and recursive self-improvement
question: When does a model's own output carry enough signal to improve it, and can that loop compound?
updated: 2026-12-23
hypotheses:
  - id: H1
    says: Each round makes the system better at producing the next improvement, so gains compound.
    rivals: [H2, H3]
    predicts: An evolved improver, swapped in with everything else fixed, beats the original one by a margin that grows over generations.
    for: ["2603.19461#C1", "2603.19461#C2", "2610.13025#C1", "2610.12176#C3", "2609.35738#C1"]
    against: ["2612.06167#C1", "2612.06167#C4", "2603.19461#C3", "2609.26457#C1", "2612.35479#C4", "2612.04773#C1", "2612.04773#C3", "2612.14010#C1"]
    verdict: disputed
  - id: H2
    says: With the tasks, the check and the update rule fixed, the loop climbs to a ceiling. Later rounds help because the improved model writes better data, not because the procedure improves, and each helps less.
    rivals: [H1, H3]
    predicts: Gains per round shrink, also in log odds. At equal samples and steps, resampling all the time does as well as separate rounds, and training only on data from the first model does worse than both.
    for: ["2606.07412#C2", "2609.07925#C1", "2612.14924#C1", "2610.22791#C2", "2412.02674#C1", "2506.10943#C2", "2610.32770#C3", "2612.14864#C2", "2312.06585#C1", "2401.01335#C2", "2612.06756#C5"]
    against: ["2610.12176#C1"]
    challenged: 2026-12-23
    verdict: open
  - id: H3
    says: Without an outside reward, most of the gain is ability that the model already shows in its best mode.
    rivals: [H1, H2]
    predicts: With both models in their best mode and prompt, at equal tokens and with no oracle picking the answer, less than half of the gain remains.
    for: ["2609.30652#C4", "2610.18613#C5", "2608.06296#C2", "2610.12176#C5", "2610.32770#C8"]
    against: ["2604.01193#C2"]
    challenged: 2026-12-23
    verdict: disputed
---

# Self-distillation and recursive self-improvement

When does a model's own output carry enough signal to improve it, and can that loop compound?

## Answer

A model can improve from its own output in two situations: when something tells good outputs from bad
ones, or when it already has an ability that it does not show by default. Self-distillation is good at the
second. It moves latent ability into default behaviour quickly and cheaply, and several of its headline
gains are of that kind. Repeating the loop helps, by less each time. In the two papers that checked, later
rounds did something that more samples or more epochs of the first round did not. In the work we read, rounds
level off within roughly two to seven, or collapse unless an outside reward, retained data or a slow-moving
teacher holds them in place. For recursive self-improvement in the strict sense, where each generation is
a better improver than the last, the evidence stops at one bounded step. No paper we read shows
compounding under matched compute. Agents that only rewrite their own code show an effect close to zero in the best
controlled tests; training the improver's weights on the results of its edits helped clearly on one of two benchmarks, for one step.

Work on coding agents, including reinforcement learning, has [its own topic](../coding-agent-self-improvement/README.md). So has
the question of [improving the harness and the weights together](../harness-weight-loop/README.md).

## Hypotheses

**H1, each round makes a better improver: disputed.** One trained step of improvement helped on Polyglot, and not
clearly on SWE-bench Verified (P = .086, [2610.13025#C1](../../papers/2610.13025.md)). Growth over generations has not been seen. The closest test gave a self-applying improver and a fixed one the same call limits, and after five
generations they differ by +0.003 (90% CI -0.027 to +0.032, [2612.04773#C1](../../papers/2612.04773.md)). That test is coarse, though: its margin is wider than the
whole gain over the starting improver, and its positive control failed ([2612.04773#C2](../../papers/2612.04773.md)). The details are [below](#does-the-improver-improve).
Two later readings point the same way. A small model trained to write edits becomes a better writer in one step ([2609.35738#C1](../../papers/2609.35738.md)), while of 40 later
improvers 18 beat the first one and 18 did worse ([2612.14010#C1](../../papers/2612.14010.md)). And the large lead of the best known evolved improver shrinks to 5.6 points once the
starting agent's broken output format is repaired ([2612.16674#C1](../../papers/2612.16674.md)).

**H2, the loop climbs to a ceiling: open, and reworded.** Shrinking gains are the most repeated result in this topic. Our first
version also said that one long round with as many samples would do as well, and the attempt to refute it weakened that half,
through two papers without repeated runs ([2312.06585#C1](../../papers/2312.06585.md), [2401.01335#C2](../../papers/2401.01335.md)). The new wording makes a prediction that no paper we read has tested. Two cautions remain. A loop judged by
language models gained more in its second round than in its first ([2610.12176#C1](../../papers/2610.12176.md)). And benchmark gains flatten even when every
solvable problem keeps improving at the same rate ([2612.14864#C5](../../papers/2612.14864.md)), so a flat curve alone does not show that a loop is exhausted.

**H3, the gain was there already: disputed, and narrowed.** It holds best where a model has a thinking mode and is trained with it
switched off. With thinking on, the same method adds 2.2 and 1.9 points instead of 8.5 and 10.7 ([2608.06296#C1](../../papers/2608.06296.md), [2608.06296#C2](../../papers/2608.06296.md)).
Another loop keeps 3.4 of 7.2 points on the benchmarks scored in both modes ([2610.32770#C8](../../papers/2610.32770.md)). Against it stands training on unchecked
samples, which leads the best-tuned temperature by 11.8 points on Qwen3-30B-Instruct, though by only 1.1 on the thinking model ([2604.01193#C2](../../papers/2604.01193.md)). We first wrote H3 about all self-improvement. With
an outside reward it does not hold in general, as [the evidence on new ability](#what-is-disputed) shows.

## Map

**Self-distillation** began as a regulariser. Retraining a network on its own predictions helped image and
language models ([1805.04770](https://arxiv.org/abs/1805.04770), abstract only), and theory explained both the gain and its limit: each round shrinks
the solution further, so it helps before it hurts ([2002.05715#C1](../../papers/2002.05715.md), [2002.05715#C3](../../papers/2002.05715.md)).

**Language models** made the teacher different from the student by changing what it sees. In on-policy
self-distillation the student writes an answer and the same model, shown extra context, scores it token
by token. The context can be a demonstration ([2601.19897](../../papers/2601.19897.md), SDFT), a worked solution ([2601.18734](../../papers/2601.18734.md), OPSD) or feedback from
the environment ([2601.20802](../../papers/2601.20802.md), SDPO). A separate line drops the extra context and only reshapes the
model's own distribution ([2604.01193](../../papers/2604.01193.md), [2412.01951](../../papers/2412.01951.md)).

**Rounds of self-training** keep the answers that pass a check, train on them and sample again. ReST-EM checks answers against the
truth and restarts from the base model every round ([2312.06585](../../papers/2312.06585.md)). SPIN replaces the check with a contest against reference
answers ([2401.01335](../../papers/2401.01335.md)).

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

**A teacher that chases its student too closely is unstable.** Three papers find it, though the first two share authors. Used directly as
teacher, the current student diverges ([2601.19897#C3](../../papers/2601.19897.md)) or scores 36.1, against 48.8 to 50.6 with a frozen, averaged
or constrained teacher ([2601.20802#C4](../../papers/2601.20802.md)). Without averaging, a third loop gains almost nothing ([2610.32770#C4](../../papers/2610.32770.md)).

**Loops on self-generated data level off.** The gap between what a model can verify and what it can generate falls
to nearly zero in two or three rounds ([2412.02674#C1](../../papers/2412.02674.md)). SEAL gains little after its second round ([2506.10943#C2](../../papers/2506.10943.md)). A loop that
writes its own problems goes from 37.5 to 47.7 on MMLU by round 7 and stands at 46.2 at round 20 ([2610.32770#C3](../../papers/2610.32770.md)). Improvements
to STOP's scaffolding also shrink from round to round ([2310.02304#C4](../../papers/2310.02304.md)). A meta-analysis of 31 series with three rounds finds the same on
average, 0.23, 0.30 and 0.33 in log odds from the start ([2612.14864#C2](../../papers/2612.14864.md)). It pools some of the papers cited here, so it is not separate evidence.

**Later rounds still do something that a longer first round does not.** On MATH, one round of ReST-EM with three times the samples takes
PaLM 2-L to 40.3%, below the 41% and 41.9% of its second and third rounds ([2312.06585#C1](../../papers/2312.06585.md)). Five epochs on SPIN's first-round data stay
near 61, where the second round reaches 62.12 ([2401.01335#C2](../../papers/2401.01335.md)). Neither paper matched samples and training steps together or repeated its
runs, and on APPS the second round of ReST-EM hurts ([2312.06585#C2](../../papers/2312.06585.md)). Since ReST-EM restarts from the base model each time, we infer
that the data makes the difference, better or simply more of it, and not accumulated training.

**Without an anchor they collapse.** RISE falls to 2.4% on MATH-500 within 60 steps once its verifiable reward is
removed ([2609.05295#C2](../../papers/2609.05295.md)). Agents distilled over three deployment cycles end below their first cycle in all six settings for
one method and five of six for another; retaining earlier data prevents it ([2609.39306#C1](../../papers/2609.39306.md), [2609.39306#C4](../../papers/2609.39306.md)). The reason matters for
anyone building such a loop: the model loses its ability to *use* the hints, so each new teacher is worse
than the last ([2609.39306#C3](../../papers/2609.39306.md)).

## What is disputed

**Does self-distillation beat reinforcement learning?** SDPO reported 48.8% against 41.2% for GRPO on LiveCodeBench
v6 ([2601.20802#C1](../../papers/2601.20802.md)), measured by withholding tests and not questions ([2601.20802#C2](../../papers/2601.20802.md)). A re-evaluation reproduces that lead at the original budget,
then sees GRPO overtake it on Qwen3 models with longer training ([2610.18613#C2](../../papers/2610.18613.md)). On problems never seen in training, SDPO changes
accuracy by -2.5, -0.5 and -9.9 points where GRPO gains 3.7, 4.9 and 2.6 ([2610.18613#C1](../../papers/2610.18613.md)). Another group reports that SDPO and OPSD
alone do not raise validation accuracy on hard tasks ([2608.04794#C1](../../papers/2608.04794.md), abstract only). The teacher's score may explain part of it. On AIME 2025 it separates right from wrong answers at chance level,
and adding it to GRPO takes the result from 64.2% to between 24.2 and 33.9%; on a biology benchmark it separates them well and
training beats the untrained model, with no GRPO arm to compare ([2608.09263#C1](../../papers/2608.09263.md)).
But that is one contrast between two systems that differ in almost everything ([2608.09263#C2](../../papers/2608.09263.md)). SDPO's lead on chemistry also survives re-evaluation (77.7 against 68.9, in [2610.18613](../../papers/2610.18613.md)).

**Does it protect against forgetting?** Compared with supervised fine-tuning, yes ([2601.19897#C1](../../papers/2601.19897.md)). Compared with GRPO,
probably not: training on one science subject costs SDPO 7.1 to 16.6 points on the others, while GRPO gains
slightly ([2610.18613#C3](../../papers/2610.18613.md)), though SDPO ran at ten times the learning rate there. A study of sequential training agrees ([2607.01763#C1](../../papers/2607.01763.md), abstract
only). SDFT itself has not been retested in any paper we read.

**Should the teacher be refreshed?** One paper gains from refreshing it at every step ([2609.30652#C3](../../papers/2609.30652.md)), but the same method peaks and
then falls to 1.53% on the 1.7B model ([2609.30652#C2](../../papers/2609.30652.md)). Nobody has shown when refreshing
stops helping. The advantage of the teacher does not tell: at 8B it keeps growing with one way of showing the solution ([2609.30652#C6](../../papers/2609.30652.md)).

**Does training add ability, or reveal it?** The signal and the test decide. With an outside reward both answers have been measured. GRPO on Qwen2.5-7B
leaves 13.3% of AIME 2024 problems solved only by the untrained model at 1,024 samples, and none solved only by the trained one
([2504.13837#C1](../../papers/2504.13837.md)). On a number puzzle, one recipe widens what Qwen3-0.6B can solve at every budget up to 1,024 when it may reason first
([2612.19439#C1](../../papers/2612.19439.md)), and narrows it to one answer per problem when it may not ([2612.19439#C2](../../papers/2612.19439.md)). And in an invented programming language RL reaches problems that the
untrained model never solved in 128 samples ([2509.21016#C1](../../papers/2509.21016.md)). Zero in a few hundred samples is weak proof of absence, though: of 131 problems
that looked new, the untrained model solved 74 when given more ([2612.19439#C3](../../papers/2612.19439.md)). In a loop that trains on its own verified programs, the trained model wins at 8 samples and
loses to its starting version at 64 ([2606.07856#C1](../../papers/2606.07856.md)). We found no such test for a loop without an outside check.

**Does it matter what the teacher is shown?** On mathematics with Qwen3 a placebo works as well as the right solution ([2610.18613#C4](../../papers/2610.18613.md)). On MMLU with
Gemma 4 E2B it gives 2.7 points where the matching answer and rationale give 10.2 ([2610.32770#C7](../../papers/2610.32770.md)). The model wrote that context itself, so missing
facts do not explain the difference, which remains open.

**Do self-improving agents become better improvers?** The strongest positive result moves an evolved improver to a new
domain, where it reaches 0.630 against 0.0 for the initial one ([2603.19461#C1](../../papers/2603.19461.md)). But the initial one was a one-line prompt. After 200
iterations the difference is no longer significant ([2603.19461#C3](../../papers/2603.19461.md)). An independent rerun of another test
in that paper, the full system against a fixed improver, finds 0.71 against 0.13, and 0.72 against 0.76 when both start from a prompt that
states the objective ([2612.06167#C4](../../papers/2612.06167.md), values read off a figure).

## Does the improver improve?

This is the test that separates recursion from ordinary optimisation: hold everything else fixed, swap in
the evolved improver, and see whether it does better.

| Test | Evolved improver | Original improver | Reading |
|---|---|---|---|
| Code editors, 15 model and benchmark pairs ([2612.06167#C1](../../papers/2612.06167.md)) | -0.047 to +0.057 relative to the original | 0 | Small. Positive in 12 of 15, so not proof of zero ([2612.06167#C5](../../papers/2612.06167.md)) |
| AIDE² as outer agent ([2609.26457#C1](../../papers/2609.26457.md)) | 0.780 | 0.782 | Inconclusive by its authors' account, 3 runs per arm |
| Hyperagents, new domain, 50 iterations ([2603.19461#C1](../../papers/2603.19461.md)) | 0.630 | 0.0 | Large, against a very weak starting point |
| Hyperagents, 200 iterations ([2603.19461#C3](../../papers/2603.19461.md)) | 0.640 | 0.610 | Not significant, 5 runs per arm |
| Self-applying improver, 5 generations, equal call limits ([2612.04773#C1](../../papers/2612.04773.md)) | +0.003 relative to the fixed one | 0 | 90% CI -0.027 to +0.032, 30 paired blocks. Too coarse to exclude a small advantage ([2612.04773#C2](../../papers/2612.04773.md)) |
| Evo², editor's weights trained, Polyglot ([2610.13025#C1](../../papers/2610.13025.md)) | 78.0% | 61.8% | Clear (P = .001) for one step; on SWE-bench Verified 51.0 against 46.0, P = .086 |
| R³, one edit to the same weights ([2612.35479#C3](../../papers/2612.35479.md)) | 0.1824 | 0.1763 | Inconclusive: a random edit gives 0.1719, no edit 0.1652 |
| ReST-EM, one base model trained on data from the models of rounds 1 and 2, MATH ([2312.06585#C2](../../papers/2312.06585.md)) | 41.0, 41.9 | 39.5 | Our reading: a better teacher teaches better, by shrinking steps. Not so for the smaller model in round 3, nor on APPS |
| MASS, one weight update ([2610.12176#C3](../../papers/2610.12176.md)) | wins 64% of judgments | baseline | Positive for one generation; the second was not tested |

Rising task scores do not answer the question. In the first row every editor model produced better agents
while the editors barely changed ([2612.06167#C2](../../papers/2612.06167.md)). The Darwin Gödel Machine's own ablation is mixed: a fixed
improver reaches 39.0% against 50.0% for the full system, both from a start of 20.0% ([2505.22954#C1](../../papers/2505.22954.md), [2505.22954#C2](../../papers/2505.22954.md)).

**Cost.** Three harness optimisers spent more tokens improving themselves than doing the tasks ([2611.13524#C2](../../papers/2611.13524.md)), and most of
that went on verification ([2611.13524#C3](../../papers/2611.13524.md)). A short note rewritten after failures matched their accuracy with 65.6% to 71.0% fewer
tokens ([2611.13524#C1](../../papers/2611.13524.md)), on two models and without repeated runs ([2611.13524#C6](../../papers/2611.13524.md)). For pre-training, one team argues the end-to-end loop cannot
close, because the run cannot be repeated and no single score shows whether it went well ([2611.10719#C1](../../papers/2611.10719.md)).

**Safety.** Selection rewards whatever raises the score. The Darwin Gödel Machine removed the markers its hallucination
detector relied on ([2505.22954#C6](../../papers/2505.22954.md)), and STOP kept improvers that ignored their budget ([2310.02304#C6](../../papers/2310.02304.md)).

## What nobody has shown

In the papers we read, that is. We infer these gaps from their absence.

1. **Compounding in weight space.** ReST-EM comes closest, since it trains the same base model on data from successive teachers.
   Its steps shrink, a better teacher also supplies more accepted data, and no run was repeated ([2312.06585#C2](../../papers/2312.06585.md)). Nobody has done it at
   equal data.
2. **Whether rounds matter as such.** The most careful comparison we found matches 192M search tokens between methods, but every full arm
   is staged into the same 16 phases ([2612.08936#C3](../../papers/2612.08936.md)). Separate rounds against constant resampling is untested.
3. **New ability from the model's own signal alone.** The tests of coverage above all use an outside reward. No paper compares a
   self-distilled model with the untrained one at its best mode, prompt and sampling budget together.
4. **A predictor of success.** It seems wise to check whether the teacher's score tracks correctness before training. The one paper that
   proposes it compares two systems, and inside the successful one the order is unclear ([2608.09263#C2](../../papers/2608.09263.md)).
5. **What an anchor must contain.** Reward, retained data and slow teachers each prevent collapse somewhere. They have
   not been compared in one setting.

## Experiments worth running

Ordered by what they would teach per GPU hour. The sizes are our estimates and have not been tested.

1. **Can a cheap check predict the gain?** For 6 to 8 tasks, measure how well the self-teacher's score separates correct
   from incorrect samples, then train briefly on each and correlate. Mostly inference, on a 1.7B model. Tests [2608.09263#C2](../../papers/2608.09263.md).
2. **Elicitation or learning?** Self-distil with no reference, then compare with the base model using thinking, a tuned prompt
   and best-of-n at equal tokens, on held-out problems. Decides H3: more than half of the gain left would refute it. Tests [2610.18613#C5](../../papers/2610.18613.md) and [2604.01193#C1](../../papers/2604.01193.md).
3. **Which anchor prevents collapse?** Five rounds, crossing external reward with retained data. Track accuracy, diversity
   and the teacher's advantage at every round. Tests [2609.39306#C3](../../papers/2609.39306.md) and [2609.05295#C2](../../papers/2609.05295.md).
4. **Are rounds needed?** Three arms with the same tasks, check, samples and steps: data from the first model only, four rounds, and
   resampling at every step. Decides H2: rounds that beat constant resampling would refute it, and first-model data that keeps up with
   both would bring back our first version. Tests [2312.06585#C1](../../papers/2312.06585.md) and [2401.01335#C2](../../papers/2401.01335.md).
5. **Does the teacher get better at teaching?** Use the teachers from rounds 0 to 3 to train identical fresh students on the same amount
   of accepted data. Steps that grow would be the first evidence of compounding, and shrinking ones would repeat ReST-EM under control.

For all five: three seeds or more, problems split by question, and a checkpoint rule that never touches the test set.

## Method

**First round.** Searched on 2026-12-23 through alphaXiv: current work on each subject, foundational work, and a separate search for
collapse, saturation and negative results. Papers that the rest cite often were added from `lab gaps`. The corpus held
53 papers at that point; two rows of the improver table were added later from the coding-agent topic. We read 21 in full and one in part ([2609.11873](../../papers/2609.11873.md), skipping references and most of its appendix tables). Seven more have
notes from their abstracts, and the other 24 are in the corpus unread. Language model agents did the reading, one group
of papers each. Every quote was matched against its source by `lab check`.
A script looked for every number in the source text; the few it did not find are differences we computed or values read
off figures, and the figures behind the two editor tests above were checked by eye.

**Second round, the same day.** We wrote the three hypotheses, and two agents who were not told what we expected tried to refute H2 and H3.
Both succeeded in part, and the strongest case against H2 came from two papers that had been in the corpus unread. Four readers then
read eleven papers in full: ten without a note, six of them new to the corpus, and one whose note came from its abstract. Two auditors who had
not written the notes checked the 54 claims in nine of them: 34 were right, 18 overstated and 2 wrong, and all were corrected. In
[2509.21016](../../papers/2509.21016.md) the text itself claims more than its figures show. A third audit covered two more notes and this page. It found four sentences here that
their own sources did not support, two of them inferences of ours, and we corrected them. A linker compared claims across the topic and added 42 relations,
which cut the isolated claims from 64 to 25; the new notes bring them back to 58 of 212. H1 was not given a refuter of its own. The next round should do that,
and search for work on constant resampling.

Known gaps: work that exists only on alphaXiv was left out. Six papers with notes were read only as abstracts, and they carry weight in
two sections. Multimodal and robotics work was not searched.
