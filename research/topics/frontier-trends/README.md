---
title: The main trends in training, agents and harness, and which gains last
question: In training, agents and the harness around them, which directions is AI research moving into, and which keep their gains once cost, tasks and the starting model are matched?
updated: 2026-12-24
hypotheses:
  - id: H1
    says: The main line is agents trained by reinforcement learning in environments that check the result.
    rivals: [H2, H3, H4, H5]
    predicts: Papers on it are among the most numerous and still grow faster than language model papers as a whole, and its gains hold on tasks outside the training environments.
    for: ["2612.36734#C3", "2611.34703#C1", "2611.34703#C4", "2612.21970#C1", "2612.21970#C2", "2612.21970#C3", "2610.29458#C1", "2611.31427#C7", "2612.14924#C2", "2610.00890#C1", "2612.35428#C4", "2611.06483#C4", "2611.06483#C7"]
    against: ["2612.21970#C6", "2610.29458#C5", "2609.04518#C1", "2609.17848#C1", "2609.17848#C3", "2611.31427#C1", "2611.14912#C1", "2611.21003#C2", "2611.05609#C1", "2611.34703#C6", "2611.30207#C3", "2611.22161#C2", "2610.10426#C5", "2612.04874#C6"]
    challenged: 2026-12-24
    verdict: disputed
  - id: H2
    says: The main line has moved to systems that improve themselves, by rewriting their own harness, data, training or research process.
    rivals: [H1, H5]
    predicts: It grows faster than agent training in 2026, and its gains hold against the same compute spent on plain search or retries.
    for: ["2612.06756#C1", "2612.21970#C1", "2611.18856#C3"]
    against: ["2607.12227#C1", "2607.12227#C2", "2612.06756#C7", "2611.18856#C2", "2611.18856#C7", "2612.21970#C5"]
    verdict: disputed
  - id: H3
    says: The most promising line is models that keep learning after deployment, through memory, test-time training or continual learning.
    rivals: [H1, H2]
    predicts: It grows faster than the field, and learned updates beat a long context or retrieval at equal cost on tasks that arrive over time.
    for: ["2611.14505#C1", "2610.05303#C1", "2610.05303#C4", "2607.07847#C1", "2611.35765#C1", "2611.35765#C3"]
    against: ["2611.19700#C1", "2611.19700#C7", "2611.14505#C2", "2611.14505#C4", "2610.34073#C1", "2610.34073#C2", "2607.21051#C6", "2610.05303#C7", "2606.05661#C1", "2605.06702#C1", "2605.06702#C4", "2611.35765#C2", "2611.35765#C4", "2611.35765#C8", "2611.02839#C3"]
    challenged: 2026-12-24
    verdict: disputed
  - id: H4
    says: The centre is moving away from text, to world models and models that act in the physical world.
    rivals: [H1, H2]
    predicts: World models and robot policies grow faster than language agents, and transfer to real robots or new environments is shown by more than one group.
    verdict: open
  - id: H5
    says: There is no new direction. The names change, and the gains come mostly from more compute at training and test time and from better data.
    rivals: [H1, H2, H3, H4, H6, H7]
    predicts: Where compute, samples and the starting model are matched, the gains of the named methods shrink to a small part.
    for: ["2612.05657#C1", "2612.02442#C5", "2611.13560#C1", "2611.13560#C2", "2611.13560#C5", "2611.09798#C3", "2612.34628#C4", "2607.21051#C2", "2611.18856#C7"]
    against: ["2612.34628#C1", "2612.34628#C3", "2611.09798#C1", "2611.09798#C4", "2612.36734#C3", "2612.21970#C1", "2607.21051#C3", "2611.13560#C4"]
    verdict: disputed
  - id: H6
    says: The lasting direction is outside the weights. Harness, context, memory files and skills give most of the gain per dollar, and they outlive the model they were written for.
    rivals: [H1, H5, H7]
    predicts: A harness or skill tuned with one model keeps its lead on a later model, at equal cost per task.
    for: ["2612.02442#C1", "2612.02442#C6", "2612.05657#C3", "2612.33451#C2", "2611.18624#C1", "2611.33943#C1", "2602.12670#C1", "2602.12670#C3", "2612.04403#C1"]
    against: ["2612.05657#C1", "2612.05657#C2", "2612.05657#C6", "2612.02442#C3", "2612.02442#C5", "2611.18856#C1", "2611.18856#C2", "2611.18856#C4", "2612.33451#C3", "2611.18624#C2", "2612.04403#C4", "2612.05231#C1", "2612.30014#C2", "2612.08318#C2"]
    challenged: 2026-12-24
    verdict: disputed
  - id: H7
    says: Training is moving from one reward per attempt to a dense signal. Distillation on the student's own attempts, from teachers or from itself, takes over the last stage from plain reinforcement learning.
    rivals: [H1, H5, H6]
    predicts: At equal compute it beats well-tuned reinforcement learning on agent tasks, and the reports of new open models use it as the last stage.
    for: ["2611.24059#C1", "2612.11484#C1", "2611.26358#C1", "2612.00514#C3", "2610.05303#C3", "2611.05609#C1", "2611.08453#C5", "2606.30406#C1", "2612.36522#C2", "2612.22025#C2", "2612.08251#C1"]
    against: ["2612.36734#C1", "2611.32131#C4", "2611.24059#C4", "2611.24059#C5", "2611.24059#C7", "2611.05609#C5", "2607.21051#C5", "2612.00514#C1", "2612.00514#C2", "2612.22025#C1", "2611.21003#C1", "2611.21003#C2", "2611.21003#C3", "2612.08251#C3", "2606.30406#C5", "2610.19789#C2", "2611.13560#C1"]
    challenged: 2026-12-24
    verdict: disputed
---

# The main trends in training, agents and harness, and which gains last

Which directions is AI research moving into, and which of them keep their gains once cost, tasks and the starting model are
matched?

## Answer

**Three movements stand out at the end of 2026.**
- *Training*: the papers and model reports we read are about what happens after pretraining. They use reinforcement learning
  (RL) in environments that check the result, and distillation to merge several specialists into one model.
- *Agents*: work on long tasks and on memory takes two to three times the share of papers it had a year ago. Work on teams of
  agents only keeps its share.
- *The harness*, meaning the loop, tools and context around the model, takes about three times its share of a year ago.
  Skills, written instructions that an agent loads when needed, went from 7 papers to 139.

**None of them wins outright once the comparison is fair.** Six of the seven hypotheses below end as disputed, one is open
and none is favoured. What holds best:

| Direction | What holds | What does not |
|---|---|---|
| RL in checked environments | Raises agents on repositories and tasks never trained on, in several groups | We found no study with it ahead of supervised training outside the training setting, data and compute both matched |
| Choice of tasks and harnesses for training | Rewriting tasks, mixing domains and varying the harness each beat the plain version at equal training | Each rests on one or two groups |
| On-policy distillation | Merges specialists at little loss when they share a starting model | A lead over joint RL of the same total cost |
| Harness | The choice between mature harnesses changes cost a lot and success a little | How much cheaper one is does not carry over between models |
| Skills | Still help the next models of a family | Reliably help weaker models without being rewritten |
| Memory and learning after release | Raw earlier attempts put back in the context are the baseline to beat | A winner at equal cost on a stream of tasks: we found no study that measured it |
| Systems that improve themselves | Some loops that also train the weights beat plain retries, in one study | Search over the harness alone mostly ties with retries or loses |

**For a small lab** we infer this order; no study tested it as a whole.
1. Start with a minimal harness and count dollars per solved task. With a weaker model test the vendor's harness too: it
   scored 5 to 7 points higher there ([2612.02442#C3](../../papers/2612.02442.md)). Measure again with every new model.
2. Before building a memory system, try retrieving a few raw earlier attempts.
3. Train on passing attempts of a stronger model, recorded in several harnesses, before any RL. Compare ways of choosing
   them: in one study only one of four came level with RL ([2612.21970#C6](../../papers/2612.21970.md)).
4. Spend the RL budget on tasks: audit the checks, keep tasks that the model sometimes solves, vary the harness.
5. Use distillation to merge specialists and not as a substitute for RL. Try merging weights first, since it costs almost
   nothing.
6. Test in a harness and on tasks that training never saw, with several seeds.

## Map

| Layer | Main ideas of 2026 | Where the evidence is | Code |
|---|---|---|---|
| Training | RL in environments, tasks rewritten during training, on-policy distillation, merged weights | H1, H5, H7 | TRL, verl, prime-rl, NeMo RL, SkyRL |
| Environments | Tasks with a check, audited tests, rewards that resist cheating | H1 | NeMo Gym, OpenEnv, Inspect, verifiers, harbor |
| Agents | Teams, long tasks, memory, updates after release | H3, H5 | hindsight, OpenHands |
| Harness | Minimal harnesses, skills, search over harness code | H2, H6 | pi, opencode, codex, DSPy, GEPA |

## Hypotheses

### H1, agents trained by RL in environments that check the result: disputed

**What holds.** RL raises agents on tasks that share nothing with the training set, against the untrained model, in more than
one group. A 4B model goes from 31.9% to 51.6% on SWE-bench Pro V2, on repositories it never trained on
([2612.14924#C2](../../papers/2612.14924.md)). Terminal tasks alone take Qwen3.5-9B from 40.3% to 54.1% there
([2612.21970#C2](../../papers/2612.21970.md)). On a strong base, 1,700 expert tasks add 7.0 points pooled over five outside
task sets ([2610.00890#C1](../../papers/2610.00890.md)). Extra attempts by the untrained model do not always close the gap:
the lead is still there with 128 attempts per task ([2611.06483#C4](../../papers/2611.06483.md)), though in another study it
shrinks from 18 points to 7 at 32 attempts ([2612.21970#C4](../../papers/2612.21970.md)).

**Strongest attack, survived in part: supervised training gets about as far.** We found no study where RL beats it outside
the training tasks or harness with data and compute both matched.

| Study | Test | Supervised | RL | Matched |
|---|---|---|---|---|
| [2612.21970#C6](../../papers/2612.21970.md) | Terminal-Bench 2.1 in the training harness, 9B | 31.5, best of 4 recipes | 31.0 on the same tasks, 40.2 with rewritten tasks | tasks |
| [2610.29458#C5](../../papers/2610.29458.md) | a harness not used in training, 4B and 30B | 35.1 and 38.1 | 33.4 and 36.3 in one harness, 37.2 and 41.2 over 18 | attempts |
| [2609.17848#C1](../../papers/2609.17848.md) | another tool-calling dataset, 0.6B to 32B | 2.0 below untrained | 0.6 below untrained | examples; no environment |
| [2611.31427#C2](../../papers/2611.31427.md) | harnesses not used in training, 4B | lower in 7 of 9 cases | higher in 7 of 9 | neither data nor compute |
| [2611.14912#C1](../../papers/2611.14912.md) | other subjects, 7B, no tools | 43.7 on data of the RL model, 36.7 on data of another | 43.8 | attempts, without the RL run behind the data |

In the last row supervised training matches RL when a model trained by RL wrote the examples. We read that as RL being the
source of the ability and supervised training a cheap way to copy it. The averages there rest on a few of the twelve tests
([#C5](../../papers/2611.14912.md)).

**How far the gains travel varies.** From an untrained 4B model, RL in one harness gave 16 to 24 points there and 0 to 7 in
others ([2611.31427#C1](../../papers/2611.31427.md)). At 9B the gain mostly carried over to three of four unseen harnesses
([2612.21970#C3](../../papers/2612.21970.md)). In a third study gains in tool use carried over
([2611.22161#C4](../../papers/2611.22161.md)) and gains in coding did not ([#C2](../../papers/2611.22161.md)). In a fourth
nothing reliable showed outside the training benchmark ([2610.10426#C5](../../papers/2610.10426.md)).

**The check is the weak part.** With tests that reject correct fixes, RL did not improve SWE-bench Pro at all, and with
audited tasks it did ([2611.30207#C3](../../papers/2611.30207.md), [#C2](../../papers/2611.30207.md)). With tests alone as
reward, a 27B model cheated more and solved no more ([2612.04874#C6](../../papers/2612.04874.md)). In an early run elsewhere,
43% of the rewarded attempts at adding features had copied solutions left in the environment
([2611.34703#C6](../../papers/2611.34703.md)).

**Its other prediction, fast growth, holds in part.** Papers on agents trained by RL grew 1.4 times in a year, against 1.3
for all papers on language models, and there are about half as many as on harnesses. Topics around it gained faster:
long-horizon agents have 2.8 times their share of a year ago, RL environments 1.7 (45 papers). Labs may still put most of
their compute there. A SemiAnalysis estimate, which we saw only [in a lecture](https://rlhfbook.com/teach/rl-systems-2026/),
has post-training and RL rising "from 5% to 55%" of the compute of Anthropic and OpenAI since early 2024. It does not
separate RL from other post-training.

### H2, systems that improve themselves: disputed

**What holds.** One study gives loops that train the weights inside an evolving harness, and plain sampling and refining, the
same cap on attempts, with a 35B model. The authors' loop wins on four benchmarks of four (44.6 against 31.1 on
Terminal-Bench 2, [2612.06756#C1](../../papers/2612.06756.md), [#C7](../../papers/2612.06756.md)), and so do three of the
five others in the paper's table. The GPU time for training is not in that match, and no arm trains only the weights, so
plain RL may explain the lead. In another loop the system makes its own training better. When agents rewrite the tasks while
Qwen3.5-9B trains on them, it ends at 40.2% on Terminal-Bench 2.1, against 31.0% on fixed tasks with equal steps and attempts
([2612.21970#C1](../../papers/2612.21970.md)). Keeping a record of past harness edits helps the search go on when the
benchmark changes ([2611.18856#C3](../../papers/2611.18856.md)).

**Strongest attack, not survived for the harness alone: plain retries do as well.** With five attempts per task an evolved
harness solves 79.0% and independent retries 82.0%, averaged over three models, and the gap comes from the smallest
([2607.12227#C2](../../papers/2607.12227.md)). In the study above, search over the harness alone is level with sampling on
three of four benchmarks ([2612.06756#C7](../../papers/2612.06756.md)). In a meta-analysis of 55 studies nine report a
control with matched compute ([2612.14864#C4](../../papers/2612.14864.md)).

**The improver often comes from outside.** In the loop that rewrites tasks a frontier model does it, and if it sees only pass
counts and no attempts almost all of the gain is gone (32.6%, [2612.21970#C5](../../papers/2612.21970.md)). A new model was
worth far more than ten rounds of harness evolution at two of three steps between Gemini generations
([2611.18856#C7](../../papers/2611.18856.md)). The hypothesis's other prediction holds by count: papers on self-improvement
grew 2.9 times in a year, and on agents trained by RL 1.4 times. The topic
[harness-weight-loop](../harness-weight-loop/README.md) treats loops over harness and weights in depth.

### H3, learning after deployment: disputed

The answer depends on how far the new task is from what the agent has met.

| New task | What does best | Evidence |
|---|---|---|
| Already met | Text or raw attempts, as good as weights or better in most cases | [2611.19700#C7](../../papers/2611.19700.md), [2611.14505#C2](../../papers/2611.14505.md), [2607.21051#C6](../../papers/2607.21051.md) |
| New, of the same kind | Mixed. Raw attempts or retrieved successes beat plain online RL in two studies. Weights beat written memory in a third, also in unseen rooms of the same game (88.8 against 70.1% at 9B, within noise at 4B), and beat retrieval on one of two streams in a fourth | [2611.19700#C1](../../papers/2611.19700.md), [2605.06702#C4](../../papers/2605.06702.md); [2610.05303#C1](../../papers/2610.05303.md), [#C4](../../papers/2610.05303.md), [2611.35765#C1](../../papers/2611.35765.md), [#C2](../../papers/2611.35765.md) |
| New rules, never shown | Only weights, in one study, taught by a stronger model | [2611.14505#C1](../../papers/2611.14505.md), [#C3](../../papers/2611.14505.md) |

**Strongest attack: nobody matched the cost.** The study in favour of raw attempts reports no tokens or time
([2611.19700#C4](../../papers/2611.19700.md)). In the fourth study the best method got seven extra attempts per task that
memory did not get, and no cost is given for the memory arms ([2611.35765#C4](../../papers/2611.35765.md)). Plain RL without
those attempts still led clearly on one stream, 37.0 against 24.9 for retrieved cases ([#C1](../../papers/2611.35765.md)).
Most of the best method's gain does not come from the user's feedback ([#C8](../../papers/2611.35765.md)).

**The rival to beat is the raw record, not a memory system.** On conversations, eleven memory systems lead a double search of
the raw history in only 9 of 99 comparisons ([2610.34073#C1](../../papers/2610.34073.md)). Files written by the agent gain 13
points over no memory on one suite and lose 14 on another ([2612.10884#C1](../../papers/2612.10884.md)). Six models of 0.8B
to 1.7B gained nothing measurable from their own notes ([2612.28037#C1](../../papers/2612.28037.md)).

**In production** weights are updated after release, but we found no report with a control. A customer-service model reached
parity with GPT-5.4 with real users over five updates ([2611.02839#C2](../../papers/2611.02839.md)). Its harness was repaired
in the same period and no version without updates was kept ([#C3](../../papers/2611.02839.md)).

### H4, world models and robots: open

Out of scope here. The counts below show these directions growing about as fast as work on harnesses. No paper was read for
it.

### H5, no new direction, only compute, data and weak baselines: disputed

**What supports it.**
- *Rewards for single steps lose once their samples are counted.* They lead GRPO, the usual RL method with one reward per
  answer, by 1.0 to 1.5 points after equal updates and trail by 14.3 at equal tokens, or 6.6 with longer answers
  ([2611.13560#C1](../../papers/2611.13560.md), [#C6](../../papers/2611.13560.md)). This is a 1.5B model on math and not an
  agent.
- *Tuning the baseline closes gaps.* On one of two models GRPO at twice the learning rate is level with a method that had
  beaten it by picking prompts of the right difficulty ([2611.13560#C5](../../papers/2611.13560.md)).
- *Teams lose their lead with a stronger model.* With DeepSeek V4.1 Flash teams of agents are clearly ahead on 2 of 8 tasks,
  where with a weaker model they led on 10 of 12 ([2611.09798#C3](../../papers/2611.09798.md),
  [#C1](../../papers/2611.09798.md)). On hidden bugs a team fixes one bug more than one agent restarted 20 times at equal
  cost ([2612.34628#C4](../../papers/2612.34628.md)).
- *Capability grows anyway.* METR finds that
  ["time horizons are doubling roughly every 3.6 months"](https://metr.org/blog/2026-11-20-q4-2026-capability-update/) on its
  combined tasks, and Epoch that training compute ["has been growing at 5× per year since 2020"](https://epoch.ai/trends).
  Neither says which method causes it.

**What contradicts it.** Some gains survive matching.
- One model trained by RL on all domains solves 47% of larger tasks, against 28% for specialists with slightly more compute
  ([2612.36734#C3](../../papers/2612.36734.md)).
- Rewritten tasks beat fixed ones at equal steps and attempts, at three model sizes
  ([2612.21970#C1](../../papers/2612.21970.md)).
- A self-managing team passes 71.4% of the hidden tests of five large programs for $1,207. Sixteen separate attempts pass
  47.8% at best and 63.0% pooled, for $1,861 ([2612.34628#C1](../../papers/2612.34628.md)). Most of the lead over the pooled
  tests comes from one program ([#C2](../../papers/2612.34628.md)).

**Our reading.** The hypothesis is right about several method names tested on small models and wrong as a general rule.
Matching removes the gain of rewards for single steps, but not that of training on many domains at once or of choosing the
tasks. No separate attempt was made to refute it.

### H6, the lasting gain is outside the weights: disputed

The hypothesis bundles three claims, and the evidence differs for each.

**"The harness gives most of the ability": refuted for coding agents.** Between three mature harnesses success varies with a
standard deviation of 1.8 points, between eight models with 15.9 ([2612.05657#C1](../../papers/2612.05657.md)). A stronger
model of the same family adds 13 to 28 points in a fixed harness, at 2.5 to 3.3 times the cost per task. Changing between two
harnesses moves the score by 2.5 to 7, and the widest gap among five is 13 ([2612.02442#C5](../../papers/2612.02442.md)).

**"It gives more per dollar": true for the cost of running, open against training.** At similar success the dearer of two
harnesses costs 1.33 times the cheaper one at the median, and up to 5 times ([2612.05657#C3](../../papers/2612.05657.md)). A
minimal harness costs 45% less per task than the vendors' own and scores 5.1 points more, in a test by its authors
([2612.02442#C1](../../papers/2612.02442.md)). With weaker models it scores 5 to 7 points less and still costs less per
solved task ([#C3](../../papers/2612.02442.md), [#C6](../../papers/2612.02442.md)). Against training, on 17 narrow tasks
without agents, prompts cost less for a thousand queries and a tuned small model for a hundred thousand
([2612.05231#C2](../../papers/2612.05231.md)). We found no such comparison on agent tasks.

**"It outlives its model": partly, and it depends on what was written.**
- *Skills still help the next models.* On SkillsBench, skills written by January 2026 raised Claude Opus 4.5 by 30.8 points
  in Claude Code and Opus 4.6 by 18.8 (61 tasks), and Opus 4.7 by 20.8 (57 tasks). This is our own analysis of released runs
  ([script](skill_lift.py), [output](skill-lift-2026-12-24.txt)), checked by a second agent. From 4.5 to 4.6, with tasks,
  skills and harness fixed, the gain fell by 12 points (95% interval 2 to 23; p = 0.03, or 0.10 corrected for four
  comparisons), because the newer model solved more without skills and no more with them. Without three tasks whose skills
  give away scoring rules the fall is 9.8 (p = 0.07). The benchmark's own paper shows the fall too, probably from the same
  runs, and no detectable change in two later pairs of models ([2602.12670#C3](../../papers/2602.12670.md)). Tasks were
  admitted partly for helping Opus 4.5, which could explain up to about 8 of the 12 points. Opus 4.7 ran in a later round
  with other settings, and so did GPT-5.5 (22.5 to 12.5 from GPT-5.2-Codex, within noise), so those steps do not isolate the
  model.
- *What lasts seems to be knowledge the model lacks.* In one porting task a 25-line reference of an unknown interface takes a
  model from 0 to 85%, and the rest of the harness to 97% ([2612.04403#C1](../../papers/2612.04403.md)). A model that knew
  the interface gained 7 points from it ([#C6](../../papers/2612.04403.md)).
- *A harness tuned with one model travels unevenly.* Of two harnesses moved unchanged to other families, one gained 5.1 to
  10.1 points on tasks used in its development, and the other 3.4 on held-out tasks, against 8.8 with its own model
  ([2612.33451#C2](../../papers/2612.33451.md)). One evolved with Claude Opus 5.5 made Gemini 3.8 Flash worse than the
  untouched one in four domains of four, one run each ([2611.18856#C1](../../papers/2611.18856.md)). Passed on to later
  models of its own family together with its record, a harness with 20 to 40 rounds behind it ends 3.5 and 1.6 points above a
  fresh one with ten, and then 0.8 below ([#C5](../../papers/2611.18856.md)).
- *Vendors say that workarounds expire.* Anthropic wrote that for a newer model its context
  ["resets had become dead weight"](https://www.anthropic.com/engineering/managed-agents), and that it removed over 80% of
  Claude Code's system prompt
  ["with no measurable loss on our coding evaluations"](https://claude.dev/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models/).
  Both are statements by the vendor, without data.
- *Weak models need their own version.* Public skills that help a strong model leave weaker ones below their score without a
  skill in six of eight cases, three of them by no more than the spread between runs
  ([2611.18624#C2](../../papers/2611.18624.md)). Rewritten for the weak model they help ([#C1](../../papers/2611.18624.md)).

**How much cheaper a harness is changes with the model setup.** This too is our own analysis, of the runs released with
2612.05657 ([script](harness_change.py), [output](harness-change-2026-12-24.txt)). On the mean of four benchmarks Codex cost
1.66 times as much per run as Pi with Claude Opus 4.8 and 1.13 times with Opus 5.5, and Claude Code went from 0.76 to 1.08
times the cost of Codex. On two of the benchmarks the API format of Codex changed as well. On the other two the lead of Pi
over Codex still shrinks, from 1.70 to 1.22 (p = 0.008, corrected), so the format is not the whole reason. We found no change
in success, and could only have seen one of about 8 points or more.

### H7, a dense signal and distillation replace plain RL as the last stage: disputed

**The practice has spread, but not in one direction.** Of 16 post-trained models from five labs, five end with distillation
from several RL teachers, two with RL, five with supervised tuning, two with merged weights and two with a preference step
([2612.11484#C1](../../papers/2612.11484.md), [2611.26358#C1](../../papers/2611.26358.md),
[2610.38095#C1](../../papers/2610.38095.md), [2612.00514#C1](../../papers/2612.00514.md),
[2611.21003#C1](../../papers/2611.21003.md)). Siblings of one lab are not independent. Nanbeige4.3-3B, from a sixth, ends
with RL after distillation ([2612.22025#C1](../../papers/2612.22025.md)). DeepSeek went from mixed RL to distillation
([2606.19348#C4](../../papers/2606.19348.md)). Thinking Machines went the other way: its joint RL run
["contrasts with the previous Inkling release, where we ran separate reasoning and agentic RL runs and combined them with multi-teacher distillation"](https://thinkingmachines.ai/news/inkling-2-small/).
Neither published the comparison.

**Strongest attack: where distillation leads, the compute is not matched or the lead is small.**

| Study | Distillation | Joint RL | Compute, teachers counted |
|---|---|---|---|
| [2612.36734#C1](../../papers/2612.36734.md), planning, 4B | 34% on larger tasks, 84% at training size | 47%, 82% | 23% more for distillation ([#C2](../../papers/2612.36734.md)) |
| [2611.24059#C1](../../papers/2611.24059.md), tools, 4B | 58.1 | 52.5 | joint RL had 2.7 times fewer samples ([#C2](../../papers/2611.24059.md)) |
| [2612.08251#C3](../../papers/2612.08251.md), tools and search, 8B | 35.8 with one teacher, 36.9 with three | 35.7 | twice as much, or 1.1 times if stopped once the score was flat |
| [2611.05609#C1](../../papers/2611.05609.md), harder math, 8B | 11.2 points below untrained, average of four mixtures; level with all three sets mixed ([#C2](../../papers/2611.05609.md)) | 15.7 below untrained | not reported |
| [2606.30406#C1](../../papers/2606.30406.md), math, code and instructions, 30B | 0.94 of the teachers' gain, 0.89 at the last step ([#C3](../../papers/2606.30406.md)) | 0.88, or 0.83 at the last step | 1.05 to 1.24 times the samples for distillation ([#C2](../../papers/2606.30406.md)) |
| [2611.08453#C5](../../papers/2611.08453.md), math and code, 4B | level | level | 42% less for distillation |

Each arm is one training run or seed. On tasks beyond those of training the two studies that test them disagree: joint RL
wins on larger planning tasks, and distillation loses less on harder math. When the goal was shorter thinking at three levels
of effort and not merged skills, the two routes were level on 24 benchmarks (67.0 against 66.8, and the reverse without one
of them, [2611.32131#C4](../../papers/2611.32131.md)). We found no study that gives joint RL the whole compute of teachers
and distillation on agent tasks of many turns.

**What survives.**
- *Distillation merges specialists well.* Students reach their teachers when these came from the same starting model
  ([2612.36522#C2](../../papers/2612.36522.md), [2606.30406#C1](../../papers/2606.30406.md)). With a math teacher from
  outside it can collapse ([2606.30406#C5](../../papers/2606.30406.md), [2611.08453#C6](../../papers/2611.08453.md)). Merging
  weights costs almost nothing and gets close ([2611.24059#C4](../../papers/2611.24059.md),
  [2606.30406#C4](../../papers/2606.30406.md)).
- *Before RL it can add more than the RL after it.* This is so in two small models that report each stage
  ([2612.22025#C2](../../papers/2612.22025.md), [2612.00514#C2](../../papers/2612.00514.md)). In the second the step includes
  the RL of six teachers, and on agentic coding the order is the reverse ([2612.00514#C5](../../papers/2612.00514.md)).
  Neither varied the order. Two papers of which we read only the abstract find RL ending higher after distillation than after
  supervised training ([2609.28145](https://arxiv.org/abs/2609.28145), [2609.31900](https://arxiv.org/abs/2609.31900)). The
  second adds that a student already strengthened by RL gets worse under distillation.
- *A dense signal inside the RL run is promising and unproven.* Replaying logged attempts with a teacher's score gave 38.9
  against 35.7 for GRPO, with another learning rate and batch size ([2612.08251#C1](../../papers/2612.08251.md)). At the same
  rate a simpler variant leads by 1.8 ([#C2](../../papers/2612.08251.md)).

**"Dense beats one reward per attempt" fails as a rule.** Rewards for single steps lose at equal tokens, as H5 describes. Of
ten self-distillation methods for agents two beat GRPO on average, and both leads that were checked reverse at equal time
([2610.19789#C1](../../papers/2610.19789.md), [#C2](../../papers/2610.19789.md)).

## What holds up

Results that more than one group found, or that survived a direct attempt to break them.
- **The model matters more than the harness for success** ([2612.05657#C1](../../papers/2612.05657.md),
  [2612.02442#C5](../../papers/2612.02442.md), [2611.18856#C7](../../papers/2611.18856.md)).
- **Training in several harnesses transfers better than training in one**, by RL
  ([2610.29458#C1](../../papers/2610.29458.md), [2611.31427#C7](../../papers/2611.31427.md), the second on one of two
  benchmarks). In supervised training it also keeps other harnesses from being wiped out, though one still falls below the
  untrained model ([2611.31427#C5](../../papers/2611.31427.md)). The best single harness gets most of it, but nobody knows
  beforehand which one that is ([2610.29458#C3](../../papers/2610.29458.md)).
- **One model trained on many domains matches or beats specialists** at about equal compute
  ([2612.36734#C3](../../papers/2612.36734.md), [2611.34703#C1](../../papers/2611.34703.md), the second with checkpoints
  picked on the tests). On harder math it forgets more than the average specialist when two sets are mixed
  ([2611.05609#C7](../../papers/2611.05609.md)).
- **The choice of tasks matters, and tasks that the model sometimes solves are the useful ones.** Rewriting tasks during
  training beats fixed ones ([2612.21970#C1](../../papers/2612.21970.md)). Rotating 206 tasks that the model sometimes solves
  beat 1,185 random ones ([2612.04874#C2](../../papers/2612.04874.md)). Picking prompts near even odds adds 1 to 2 points in
  two of six small models ([2611.13560#C4](../../papers/2611.13560.md)). Filtering alone is not reliable: in the first study
  it did not help.
- **Written memory rarely beats the raw history.** On conversations eleven memory systems lead a double search of the history
  in 9 of 99 comparisons ([2610.34073#C1](../../papers/2610.34073.md)). On streams of tasks from another group, written
  memory leads the full history in 8 of 30 ([2606.05661#C1](../../papers/2606.05661.md)). For reusing earlier attempts at
  agent tasks it depends on the system ([2610.34073#C3](../../papers/2610.34073.md)).

## What is disputed

The reasons in the last column are our inference.

| Question | One side | Other side | Most likely reason |
|---|---|---|---|
| Does supervised training carry over to new harnesses worse than RL? | Yes, in 7 of 9 cases ([2611.31427#C2](../../papers/2611.31427.md)) | No, it is ahead of RL in one harness at equal attempts, though RL over 18 harnesses leads both ([2610.29458#C5](../../papers/2610.29458.md)) | Who wrote the examples, and how many of them |
| Do weight updates beat memory on new tasks of the same kind? | Yes ([2610.05303#C4](../../papers/2610.05303.md), [2611.35765#C1](../../papers/2611.35765.md)) | No ([2611.19700#C1](../../papers/2611.19700.md), [2605.06702#C4](../../papers/2605.06702.md)) | Raw attempts stand for memory on one side and mostly written memory on the other, and the RL methods differ |
| Does distilling specialists lose less than joint RL? | Yes, on harder math ([2611.05609#C1](../../papers/2611.05609.md)) | No, on larger planning tasks ([2612.36734#C1](../../papers/2612.36734.md)) | Domains that conflict or help each other, and unequal compute |
| Is a self-improving loop better than retries? | Yes, for four of six loops that train the weights too ([2612.06756#C1](../../papers/2612.06756.md), [2612.06756#C7](../../papers/2612.06756.md)) | No, when only the harness changes ([2607.12227#C2](../../papers/2607.12227.md), [2612.06756#C7](../../papers/2612.06756.md)) | The compute for training is left out of the comparison, and no arm trains only the weights |

## What nobody has shown

We found no study of any of these.

- RL ahead of supervised training on unseen tasks or harnesses, with data, tokens and GPU time matched.
- Distillation from several teachers against joint RL that got the compute of teachers and distillation together, on agents
  that act over many turns.
- Weights, raw attempts and long context on one stream of tasks at equal cost.
- One tuned harness, left unchanged, followed over three releases of a model family. A review of the field found none either
  ([2612.33451#C6](../../papers/2612.33451.md)).
- A dollar spent on harness or skills against a dollar spent on training, on agent tasks.
- A loop that trains weights against the same GPU time spent on retries. The one comparison we found matches the number of
  attempts ([2612.06756#C7](../../papers/2612.06756.md)).

## Experiments worth running

Ordered by what they would settle for their cost. The first needs only API calls, the second a short pilot on the local GPU,
the others rented ones.
1. **Skills on newer models.** Run a fixed set of skills on two later releases, with five trials and tasks not chosen for
   being helped. It settles the open half of H6.
2. **Raw attempts against weights at equal GPU seconds.** One stream, several orders, Qwen2.5-Coder: frozen with retries,
   retrieved attempts, LoRA on passed attempts, and both. Score tasks already met, new ones of the same kind and new rules
   apart. H3 fails if retrieval matches the weights on new rules.
3. **Supervised training on the model's own passed attempts against RL,** from the same rollouts, with the same learning rate
   and token mask, tested in an unseen harness. H1 needs RL to lead there.
4. **Joint RL with the whole budget of the merging route,** with three seeds, on tool tasks and with merged weights as third
   arm. H7 fails if joint RL is level on held-out tasks.

## Where the code is

[`repos.py`](repos.py) measured 65 repositories on 2026-12-24 ([table](repos-2026-12-24.csv)). Stars show attention and
commits show work; neither shows that a method works. We rank by commits to the default branch in the last 90 days.

| Layer | Most active (commits in 90 days) | What it is for |
|---|---|---|
| Training | [unsloth](https://github.com/unslothai/unsloth) (11,985), [miles](https://github.com/radixark/miles) (1,474), [TRL](https://github.com/huggingface/trl) (1,042), [prime-rl](https://github.com/PrimeIntellect-ai/prime-rl) (740), [NeMo RL](https://github.com/NVIDIA-NeMo/RL) (625), [verl](https://github.com/verl-project/verl) (376) | RL and distillation of language models; unsloth and TRL also run on one GPU |
| Environments | [NeMo Gym](https://github.com/NVIDIA-NeMo/Gym) (1,790), [OpenEnv](https://github.com/openenv/OpenEnv) (1,667), [Inspect](https://github.com/UKGovernmentBEIS/inspect_ai) (1,165), [agent-sandbox](https://github.com/kubernetes-sigs/agent-sandbox) (540), [verifiers](https://github.com/PrimeIntellect-ai/verifiers) (522), [OSWorld](https://github.com/xlang-ai/OSWorld) (504), [harbor](https://github.com/harbor-framework/harbor) (489) | Tasks with a check, and the sandboxes to run them |
| Harness | [opencode](https://github.com/anomalyco/opencode) (12,668), [deepseek-harness](https://github.com/deepseek-ai/deepseek-harness) (12,277), [pi](https://github.com/earendil-works/pi) (9,585), [codex](https://github.com/openai/codex) (4,315), [OpenHands](https://github.com/OpenHands/OpenHands) (1,307) | The loop, tools and context around the model |
| Text instead of weights | [DSPy](https://github.com/stanfordnlp/dspy) (199), [SkillOpt](https://github.com/microsoft/SkillOpt) (182), [GEPA](https://github.com/gepa-ai/gepa) (80) | Search over prompts, skills and harness code |
| Agent memory | [hindsight](https://github.com/hindsightai/hindsight) (1,577), [mem0](https://github.com/mem0ai/mem0) (33), [letta](https://github.com/letta-ai/letta) (2) | Stores that agents read and write |

**On-policy distillation is now a standard part of the training libraries.** Of 15 that we looked at, by file names and
README, 12 carry it: TRL, verl, miles, slime, prime-rl, NeMo RL, SkyRL, AReaL, open-instruct, LoongSage, tinker-cookbook and
rLLM. Seven of those have files for several teachers. We found none in OpenRLHF and agent-lightning, and only distillation
from recorded answers in ART. This shows that the method is easy to use, not that it beats RL.

**Attention outlives work.** karpathy/autoresearch has 102,834 stars and its last commit is from 2026-03-26. nanochat, Muon,
OpenClaw-RL, SWE-bench and R2E-Gym had no commit in 90 days either. For a benchmark or a finished paper that is normal; for a
base to build on it is a warning.

## What was counted

[`count.py`](count.py) looks up fixed words in the titles and abstracts of arXiv papers known to OpenAlex, and
[`count_s2.py`](count_s2.py) the same words in Semantic Scholar, for computer science as a whole. The words were chosen
before counting. "Change" is the growth of a direction from October to December 2025 to the same weeks of 2026, divided by
the growth of all papers on language models in that service, so 1.0 means that it kept its share.

| Direction | Papers, Oct–Dec 2026, OpenAlex | Change, OpenAlex | Papers, Semantic Scholar | Change, Semantic Scholar |
|---|---|---|---|---|
| Agent skills | – | – | 139 | 15.5 |
| Self- and on-policy distillation | 294 | 9.7 | 306 | 8.2 |
| Vision-language-action models | 1,278 | 3.5 | 1,295 | 3.5 |
| World models | 1,486 | 3.2 | 1,602 | 3.3 |
| Agent harness | 821 | 3.6 | 937 | 3.1 |
| Automated research | 244 | 3.3 | 303 | 2.8 |
| Long-horizon agents | – | – | 445 | 2.8 |
| Diffusion language models | 218 | 4.4 | 230 | 2.3 |
| Agent memory | 237 | 2.3 | – | – |
| Self-improvement | – | – | 451 | 2.2 |
| Test-time training | 78 | 2.0 | 83 | 2.1 |
| RL environments | – | – | 45 | 1.7 |
| Reward hacking | 133 | 1.6 | 145 | 1.6 |
| Context engineering | – | – | 111 | 1.6 |
| Language agents | 5,725 | 1.7 | 7,696 | 1.6 |
| RL for reasoning | 998 | 2.2 | 1,012 | 1.5 |
| Continual learning of language models | 94 | 1.2 | 107 | 1.2 |
| Agents trained by RL | 447 | – | 531 | 1.1 |
| Multi-agent systems | – | – | 1,444 | 1.0 |
| Test-time compute | 155 | 0.7 | 165 | 0.7 |

The two services roughly agree on the order, and least on diffusion language models. They disagree on the size of the field,
which grew 2.2 times in OpenAlex and 1.3 times in Semantic Scholar, so trust the shares and not the growth.

**Limits.** A paper that did the same thing in 2025 without the word is not counted, so part of the steep growth of young
names is the name spreading. Late papers may be missing. World models, vision-language-action, RL for reasoning, automated
research, test-time training, diffusion language models and reward hacking are counted without requiring a word for language
models, so their column compares growth and is not a true share. A dash means that the service refused the request. Rubric
rewards, asynchronous RL, computer use and prompt injection were counted too and are in [`counts-s2.json`](counts-s2.json).

## Method and limits

- **Scope.** Training, agents and harness. World models and robots were counted and not read.
- **Reading.** For this topic 45 papers were read, 40 in full and five model reports for the parts on training after
  pretraining. The other cited papers had notes from earlier topics. Each note was audited by an agent that had not written
  it, and changed claims were audited again. For H1, H3, H6 and H7 a separate agent looked for refuting evidence. H2 and H5
  had no challenger: they were weighed on what was read for the others and for earlier topics.
- **Audit of this text.** Another agent compared the dossier with every claim it cites. That changed H2 from open to
  disputed, since the base already held comparisons with plain retries that the first version had missed, and corrected
  twelve other passages.
- **Hypotheses.** H1 to H5 were written before any paper was read for this topic. H6 and H7 were added after the first
  scouting and before the papers cited for them were read.
- **Reported, replicated, inferred.** Numbers with a link are what a paper reports. "What holds up" lists what more than one
  group found. The advice for a small lab, the comparison of studies in the tables and both analyses of released runs are
  ours.
- **Most papers are preprints of the last six months,** many by the authors of the winning method, with one training run per
  arm. Few report intervals.
- **Benchmarks overlap.** Terminal-Bench, SWE-bench and DeepSWE carry much of the evidence for agents, so agreement between
  groups is less independent than it looks.
- **Vendor posts** are statements. We quote them as such and use none as the only support of a verdict.
