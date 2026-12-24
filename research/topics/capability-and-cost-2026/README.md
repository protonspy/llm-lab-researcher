---
title: How frontier labs raised capability and held cost down in 2026
question: Through which means did Anthropic, OpenAI and DeepSeek make models more capable in 2026 while the price stayed low, and which of them can a small lab use?
updated: 2026-12-24
hypotheses:
  - id: H1
    says: Architecture and serving did it. Sparse experts, sparse attention, low precision, caching and speculative decoding cut the cost of a token, and the savings paid for larger models.
    rivals: [H2, H3, H5]
    predicts: Ablations at equal quality show large savings per token from these parts, and prices fall most where they were adopted.
    for: ["2606.19348#C1", "2606.19348#C6", "2609.19969#C1", "2609.19969#C3"]
    against: ["2608.29843#C2", "2608.29843#C3", "2609.19969#C2", "2612.19087#C2"]
    challenged: 2026-12-24
    verdict: disputed
  - id: H2
    says: Post-training did it. Reinforcement learning and distillation from a larger model put more ability into a model of the same size and price.
    rivals: [H1, H3, H5]
    predicts: Models that share a base and a price differ widely in ability, and the compute of post-training is small next to that of pretraining.
    for: ["2612.35428#C1", "2612.35428#C4", "2609.19969#C5", "2610.00890#C1", "2610.00890#C3", "2611.22161#C1", "2512.13607#C1", "2612.35831#C4", "2612.36051#C1"]
    against: ["2610.00890#C2", "2611.22161#C2", "2611.22161#C3", "2611.22161#C6", "2612.09708#C3", "2612.09708#C4", "2612.39507#C2", "2610.10478#C2", "2607.16097#C3"]
    challenged: 2026-12-24
    verdict: disputed
  - id: H3
    says: Better pretraining did it. Data, optimisers and training recipes give more ability for the same training compute.
    rivals: [H1, H2, H5]
    predicts: At equal training compute, new recipes match older models of several times the compute.
    for: ["2610.10478#C1", "2610.10478#C2", "2607.16097#C5"]
    against: ["2610.10478#C3", "2610.10478#C6"]
    verdict: open
  - id: H4
    says: AI doing AI research sped up all of the above.
    rivals: [H5, H6]
    predicts: Measured, and not only self-reported, research output per researcher or per unit of compute rises after coding agents are adopted.
    for: ["2612.03329#C1"]
    against: ["2612.03329#C2", "2612.03329#C5", "2609.26457#C1"]
    challenged: 2026-12-24
    verdict: disputed
  - id: H5
    says: The premise is partly wrong. The price of a token fell through cheaper hardware, scale and competition, while a task at the frontier uses many more tokens and costs as much or more.
    rivals: [H1, H2, H3]
    predicts: Cost per solved task at the frontier is flat or rising in 2026 although the price per token falls, and spending on compute grows as fast as ability.
    for: ["2612.27331#C1", "2612.27331#C3", "2610.14146#C1", "2511.23455#C2", "2604.22750#C1"]
    against: ["2612.27331#C2", "2610.14146#C2", "2604.22750#C2", "2612.35831#C1", "2608.29843#C3"]
    challenged: 2026-12-24
    verdict: disputed
  - id: H6
    says: More compute and more staff did it, and the methods matter less. Added on 2026-12-24, after the challenge to H4 named it as the missing rival, so it explains what had already been seen.
    rivals: [H2, H3, H4]
    predicts: Ability at equal training compute barely improves from one year to the next.
    for: ["2612.36051#C5"]
    against: ["2612.36051#C1"]
    verdict: open
---

# How frontier labs raised capability and held cost down in 2026

Through which means did Anthropic, OpenAI and DeepSeek make models more capable in 2026 while the price stayed low, and
which of them can a small lab use?

## Answer

**On fixed tasks the premise holds.** On two public boards that keep the tasks the same, the best model of the day solved
more of them, and each solved task cost several times less by the end of 2026. This is our own calculation from the rows
of the boards ([data](cost-per-solved-2026-12-24.csv), [script](cost_per_solved.py)). On Terminal-Bench 4.1 the best
Claude Opus went from 23.6% at $83 per solved task in May to 70.3% at $16 in December. On ARC-AGI-2, whose test set is not
public, the record went from 84.6% at $16.10 in February to 95.8% at $1.01 in November. Most of that second fall, 7.3
times, had come by April at an equal score.

**It does not hold on users' own tasks**, which also changed over time. There the model ranked first went from $1.98 to
$10.98 per task between July and December, while a fixed level of quality became about 7 to 33 times cheaper
([2612.27331#C1](../../papers/2612.27331.md), [#C2](../../papers/2612.27331.md)). So a fixed level got cheaper in both
places, and the top model got dearer only there.

**The cause differs by product line.** We split each fall into three factors: more tasks solved, fewer tokens per attempt,
and a smaller bill per token. For Claude Opus the largest is that it solves more, for GPT Sol that it uses fewer tokens,
and for GPT Astra and DeepSeek that a token costs less. DeepSeek's 30 times compares V4-Pro with a much smaller model.

**What made the models better is best shown for post-training, and only at open labs.** When the base stays the same and
only the later training changes, scores on agent tasks often rise by 5 to 20 points. In the one run we found that followed
tokens closely, most of the gain came at equal tokens. Two limits apply. At least one vendor spent more on this stage than
on pretraining, so it is not always cheap. And some gains vanish in another harness or on other tasks, while several of
the largest are on DeepSWE, where 46.5% of the passes were judged wrong, so their real size is unknown. We found no such
comparison from OpenAI or Anthropic for a 2026 model. What they say about their own causes is a statement and not a
measurement.

**For a small lab**, we infer this order: start from the strongest open base, train on traces of a stronger model before
any reinforcement learning, charge for tokens in the reward, fix the harness and the cache before training anything, and
count cost per solved task on tests that were checked.

## The numbers behind the answer

Terminal-Bench 4.1: 66 tasks, 5 attempts each, every model at maximum effort, OpenAI's in Codex and the others here in
Claude Code. Dates are those of the model's release. Version 4 came out after some of them, so we infer that the older
models were run on it later.

| From, to | Days | Solved | $ per solved task | Cheaper by | = more solved | x fewer tokens | x cheaper token |
|---|---|---|---|---|---|---|---|
| Claude Opus 4.8, 5.6 | 207 | 23.6% to 70.3% | 83.09 to 16.03 | 5.2 | 2.97 | 1.49 | 1.17 |
| Claude Sonnet 5, 5.6 | 174 | 12.1% to 69.4% | 240.10 to 7.30 | 32.9 | 5.72 | 5.45 | 1.05 |
| Claude Fable 5, 5.2 | 153 | 44.8% to 65.8% | 49.09 to 76.00 | 0.65 (dearer) | 1.47 | 0.24 | 1.83 |
| GPT-5.6 Sol, 6.2 Sol | 144 | 38.5% to 61.5% | 20.01 to 1.72 | 11.6 | 1.60 | 4.06 | 1.79 |
| GPT-6 Astra, 6.3 Astra | 99 | 60.3% to 68.2% | 16.42 to 7.35 | 2.2 | 1.13 | 1.04 | 1.90 |
| DeepSeek V4 Pro 0813, V4.1 Flash 1214 | 123 | 6.7% to 57.0% | 33.05 to 0.37 | 90 | 8.55 | 0.35 | 30.4 |
| DeepSeek V4.1 Flash 1017, 1214 | 58 | 38.5% to 57.0% | 1.46 to 0.37 | 4.0 | 1.48 | 0.74 | 3.62 |
| Kimi K3, K3.1 Pro (same base) | 100 | 23.0% to 59.7% | 25.26 to 5.52 | 4.6 | 2.59 | 1.56 | 1.14 |

How far to trust it:
- "Cheaper token" is the bill divided by all tokens, cached ones included. It mixes list price, caching and the share of
  output.
- "Fewer tokens" is mostly input read again at each step. Output per attempt fell only 1.5 times for GPT Sol and rose
  slightly for Opus.
- Maximum effort flatters the fall for GPT Astra: from its cheaper high setting (60.0% at $11.46) it is 1.6 times and not
  2.2.
- We leave out Copilot Fusion, a product that is not one model. It leads the board at 71.2% and $8.46 per solved task.
- The board does not say how it computes cost. List prices are not what serving costs the lab.
- The tasks have been public since [28 August 2026](https://www.tbench.ai/news/terminal-bench-4-0). Models released later
  may have seen them, which would inflate their share solved. That version also dropped eight tasks, two of them because
  the newest models always solved them, which makes older models look worse.
- An outside re-grading found that 10.4% of the passes on this version were wrong
  ([2612.39507#C1](../../papers/2612.39507.md)).
- The board prints intervals of 2 to 3 points. A binomial one at 95% would be about 5, so the first four models overlap.
  We chose the pairs, by product line.
- ARC-AGI-2 does not have the problem of public tasks, but its scores are near the ceiling. At maximum effort it disagrees
  with three rows: Fable 5 to 5.2 gets 2.0 times cheaper there, DeepSeek 7.5 times and not 90, and GPT Sol gets cheaper
  but solves less (92.5% to 85.8%).

## Hypotheses

### H1, architecture and serving: disputed
**What holds.** The savings exist. DeepSeek estimates that V4-Pro needs 27% of the operations and 10% of the cache of V3.2
per token at one million tokens of context ([2606.19348#C1](../../papers/2606.19348.md)), and measures 1.50 to 1.73 times
faster inference from one kernel ([2606.19348#C6](../../papers/2606.19348.md)). OpenAI says that new low-level code, part
of it written by its model, ["reduced end-to-end serving costs by
20%"](https://openai.com/index/gpt-5-6-frontier-intelligence-efficiency/), without a baseline. Anthropic says that Opus
5.5 ["requires less compute to serve than Opus 5"](https://www.anthropic.com/news/claude-opus-5-5), without a figure.

**What does not.** Most of these are estimates for whole models, or come without a quality score. The gain also depends on
length: below about 100K tokens V4.1-Flash needs more operations than V4-Flash
([2609.19969#C2](../../papers/2609.19969.md)).

**Strongest attack, survived in part: prices do not always follow the savings.** DeepSeek cut the output price of V4-Pro
by 75% on the day of release, then raised it 2.3 times in August ([price
page](https://api-docs.deepseek.com/quick_start/pricing) and its archived copies). An index over the market finds that
quality-adjusted price fell in 2025 because better models entered at similar prices
([2608.29843#C3](../../papers/2608.29843.md)), and finds no established fall in 2026
([2608.29843#C2](../../papers/2608.29843.md)). The index covers the whole market and does not single out who adopted what,
and DeepSeek's cached input did get much cheaper. We found no test of whether the savings paid for larger models.

### H2, post-training: disputed, first half well supported
**First prediction, same base and different ability: it held.**
- INTELLECT-4 and DeepSeek's own model share a base and differ by 6.3 points over 14 agent benchmarks, each in its own
  harness ([2612.35428#C1](../../papers/2612.35428.md), [#C2](../../papers/2612.35428.md)).
- In that run, reinforcement learning alone took DeepSWE from 38.0% to 56.6%, and most of it came at equal tokens
  ([2612.35428#C4](../../papers/2612.35428.md)).
- One epoch on 1,700 tasks raised Kimi K2.7 Code by 7.0 points pooled over six benchmarks
  ([2610.00890#C1](../../papers/2610.00890.md)), also on those released after the training data was collected
  ([#C3](../../papers/2610.00890.md)), though not significantly on three of them alone
  ([#C2](../../papers/2610.00890.md)).
- Z.ai says GLM-5.3 has the same base as GLM-5.2 and that ["every gain comes from
  post-training"](https://www.alphaxiv.org/abs/2608.glm-5). DeepSWE goes from 46.2 to 66.9 by its own report, at the [same
  list price](https://docs.z.ai/guides/overview/pricing). An outside study of 40 contest problems finds a small gain, 83%
  to 86%, with 1.7 times fewer tokens ([2612.35831#C4](../../papers/2612.35831.md)).
- Kimi K3.1 Pro is called a post-trained K3 by its vendor. In the table above it solves 2.6 times as many tasks with fewer
  tokens.

**Second prediction, small compute: undecided, and false for one vendor.** Cursor says that post-training of Composer 1.5
["even surpasses the amount used to pretrain the base model"](https://cursor.com/blog/composer-1-5). INTELLECT-4 used
about 104,000 GPU-hours for reinforcement learning, which its paper does not set against pretraining
([2612.35428#C5](../../papers/2612.35428.md)). In small models the share can be about 1%
([2612.36051#C1](../../papers/2612.36051.md)), a figure that leaves out discarded samples
([2612.36051#C3](../../papers/2612.36051.md)).

**Strongest attack, survived in part: the gains are narrower than the headlines.** One adapter trained on expert tasks
gained 6.3 points on Terminal-Bench 2.1 in a harness it knew and 1.6, with an interval that includes zero, in one it did
not ([2611.22161#C2](../../papers/2611.22161.md)). Trained models sampled 1.23 to 2.07 times as many tokens per attempt
([2611.22161#C6](../../papers/2611.22161.md)). A model tuned on twelve benchmarks rose on all of them and fell on two of
six kept out ([2612.09708#C3](../../papers/2612.09708.md)). A stricter grading of DeepSWE cuts DeepSeek V4.1-Flash from
70.5% to 17.9% and GPT-6.2 Astra only from 72.1% to 68.6% ([2612.39507#C2](../../papers/2612.39507.md)). That grader has
no outside check. It compares finished models, so it does not say how much of a training gain is real, and it can also
raise one: from GPT-5.6 Sol to GPT-6.2 Sol the tests show 3.0 points and the stricter grading 40.9
([2612.39507#C3](../../papers/2612.39507.md)).

### H3, better pretraining: open
We did not examine this well. Two agents that were about to write notes on papers in this area were stopped by a safety
classifier, and we did not try again by another route. What the base holds is indirect. Given one and the same tuning,
three bases ended at 28.5, 53.1 and 61.2 on SWE-bench Verified, and the vendors' full post-training scores 7.4 to 10.3
more ([2610.10478#C2](../../papers/2610.10478.md)). We infer that the weakest base loses more (24.6 points) than a
vendor's fuller recipe adds over the common one. Without any post-training, five of six bases solve nothing
([#C3](../../papers/2610.10478.md)). Size, lab and recipe vary together ([2610.10478#C6](../../papers/2610.10478.md)), and
training compute is not given. OpenAI reports a faster fall of its pretraining loss and credits
["mostly"](https://openai.com/index/perplexity-and-intelligence/) long-term research and compute.

### H4, AI doing AI research: disputed
**For.** Anthropic reports that progress on its internal index became [2.17 times
faster](https://assets.claude.com/5138206ba4bff1f425c849a6198b806a4d962ad5.pdf) from October 2025 (95% interval 1.74 to
2.67). It says the start of this was mainly not due to AI. METR, with access to redacted evidence,
[guesses](https://metr.org/blog/2026-11-05-anthropic-ai-rd-acceleration-assessment/) that about 80% of the speed-up as it
stood in October 2026 was. That is the pace at one moment and not the sum since 2025.

**Strongest attack, which it did not survive.** The 2.17 moves between 1.1 and 4.0 with the statistical link function
alone, in the same report. On METR's [own tasks](https://metr.org/blog/2026-11-20-q4-2026-capability-update/) the change
since October 2025 is 1.10 for all public models (0.59 to 1.91), 1.26 for Anthropic (0.66 to 2.16) and 0.94 for OpenAI
(0.53 to 1.90). All three intervals include no change. Agents do beat published methods on bounded research tasks when the
best of seven tries counts ([2612.03329#C1](../../papers/2612.03329.md)), but the median agent does so on half of them
([2612.03329#C5](../../papers/2612.03329.md)). We found no published count of accepted improvements per researcher or
per GPU-hour, which is what the hypothesis predicts.

### H5, the premise is wrong: disputed, wrong on fixed tasks and right on users' own tasks
**On fixed tasks its main prediction failed.** Cost per solved task fell; see the table above. On 77 long tasks it also
fell in three of four pairs of successive models, all below the frontier, with costs that are partly extrapolated
([2610.14146#C2](../../papers/2610.14146.md)).

**What survives: outside the boards, the best model of the day can cost more.** On users' own tasks it cost 5.5 times more
in December than in July, while confirmed completion went from 85% to 91% ([2612.27331#C1](../../papers/2612.27331.md),
[#C3](../../papers/2612.27331.md)). The study does not separate harder tasks, longer sessions, price and tokens
([#C6](../../papers/2612.27331.md)). Until late 2025 the cost of running the record model on a whole benchmark rose too
([2511.23455#C2](../../papers/2511.23455.md)). In one agent test with a fixed harness a solved task went from $0.70 with
GPT-5 to $1.95 with GPT-6 Astra ([2604.22750#C1](../../papers/2604.22750.md)). More effort on the same model multiplies
the cost of the same solved tasks 2.5 to 5 times for two models, and less for five of the other six
([2610.34491#C1](../../papers/2610.34491.md)).

**More tokens are not always the reason.** GPT-6 Astra used the fewest tokens of the twelve models in that same test and
was still the second dearest per task ([2604.22750#C1](../../papers/2604.22750.md)), because its tokens cost more. On
Terminal-Bench 4.1 the same model is cheaper per solved task than GPT-5.6 Sol ($16.42 against $20.01). Claude Fable 5.2 is
the opposite case, with four times the tokens of Fable 5.

### H6, more compute and staff: open
Added after the challenge. Training compute of frontier models grows about [5 times a year](https://epoch.ai/trends). In
models of up to 8B, each doubling of training compute adds 0.58 units of an ability index
([2612.36051#C5](../../papers/2612.36051.md)), and reinforcement learning for about 1% more compute adds nearly as much,
which speaks against H6 ([#C1](../../papers/2612.36051.md)). METR is confident that faster growth of compute does not
explain the acceleration at Anthropic, on evidence it could not publish.

## Who pays

What we found does not suggest that the labs sell below the cost of serving. Secondhand reports of Anthropic's prospectus put
its [cost of
revenue](https://dev.to/tokely/anthropics-s-1-serving-1-of-claude-now-costs-145-cents-so-where-does-the-money-go-60o) at
60.5 cents per dollar of revenue in 2025 and 14.5 cents in the first nine months of 2026;
[CNBC](https://www.cnbc.com/2026/10/30/anthropic-ipo-s1-revenue-compute.html) agrees for the first half of the year. We
could not read the filing. The figure leaves training out. DeepSeek estimated in February 2025, from an assumed rent per
GPU, a daily serving cost of
[$87,072](https://github.com/deepseek-ai/open-infra-index/blob/main/202502OpenSourceWeek/day_6_one_more_thing_deepseekV3R1_inference_system_overview.md)
against a theoretical revenue of $562,027, and said that the real revenue was much lower. We infer that margins, investors
and customers pay for training, and that a price says little about cost: a list price cannot tell a small model at a high
margin from a large one at a low margin ([2612.19087#C4](../../papers/2612.19087.md)).

## Map

- **Solve more**: bases of rising quality (H3), then many synthetic tasks with checked rewards. DeepSeek credits nearly
  all of its gain after pretraining to [better and more tasks](../../papers/2609.19969.md) under an unchanged algorithm
  (#C6), without an experiment that separates the two.
- **Merge specialists**: [DeepSeek-V4](../../papers/2606.19348.md) trains more than ten and merges them by on-policy
  distillation (#C4); V4.1-Flash uses over 40. On a 4B model this saved 42% of the operations against joint training on
  two domains and 31.6% on four ([2611.08453#C5](../../papers/2611.08453.md)).
- **Spend fewer tokens**: a penalty on length cut the thinking of GLM-4.5-Air by 70% on AIME with equal accuracy
  ([2611.32131#C1](../../papers/2611.32131.md)). On 40 contest problems tokens fell 8.5 times from o1 to GPT-6 Astra, and
  about 2.8 times up to the last model that could not have seen the problems
  ([2612.35831#C1](../../papers/2612.35831.md)).
- **Pay less for a token**: smaller active size, shared cache, cached input. This is where DeepSeek stands out.
- **Choose the model and effort per task**: a small model at high effort beat its larger sibling at low effort on both
  score and cost ([2610.34491#C3](../../papers/2610.34491.md)).

## What holds up

- **At a fixed level, price falls fast.** Four groups agree on the direction and not on the rate: 15 times in a little
  over three months for one level on users' tasks ([2612.27331#C2](../../papers/2612.27331.md)), 5.3 times a year on
  GPQA-Diamond ([2511.23455#C1](../../papers/2511.23455.md)), about 40% a year for the market average
  ([2608.29843#C1](../../papers/2608.29843.md)), and [47% a
  quarter](https://epoch.ai/publications/the-plunging-price-of-thought) by Epoch, averaged over five benchmarks and slower
  as a level gets older.
- **The same base can end far apart.** NVIDIA, Prime Intellect, DeepSeek, Z.ai and the group behind the Kimi K2.7 study
  each report it.
- **List price misleads.** In 32% of comparisons the model with the lower list price had the higher bill
  ([2603.23971#C1](../../papers/2603.23971.md)), and ignoring cached tokens can turn the sign of a comparison
  ([2612.15434#C1](../../papers/2612.15434.md)).
- **The harness is a lever, of uncertain size.** Changing only the harness cut cost per task by 72% on average at a
  similar share solved in one test ([2604.22750#C4](../../papers/2604.22750.md)). Between four others, on users' tasks,
  the difference was 20 to 30% ([2612.27331#C5](../../papers/2612.27331.md)).

## What is disputed

- **Whether 2026 sped up.** Anthropic says so of itself. METR's tasks do not show it for the public frontier. Epoch's
  [index](https://epoch.ai/trends) is described as linear since September 2024, and the page mentions no test for a change
  in 2026. The likely reason is that the measures differ, and that Anthropic started 2025 behind the frontier.
- **Whether more post-training means more or fewer tokens.** Both occur. INTELLECT-4, with a charge for tokens in its
  reward, ends 17% to 22% higher per attempt ([2612.35428#C4](../../papers/2612.35428.md)). DeepSeek's series end level or
  up to double ([2609.19969#C5](../../papers/2609.19969.md)). We cannot say what decides.
- **How good the cheap open models are.** By its own tests DeepSeek V4.1-Flash is level with Opus 5 on DeepSWE and far
  behind on harder ones ([2609.19969#C8](../../papers/2609.19969.md)). After re-grading it is still the cheapest per
  solved task and solves about half as much ([2612.39507#C7](../../papers/2612.39507.md)).

## What nobody has shown

1. How much of a gain at OpenAI or Anthropic comes from post-training, from the base or from compute. We found no
   published comparison on one base for a 2026 model of theirs.
2. Whether same-base gains hold at an equal number of tokens, in one harness, on tasks newer than both models.
3. What serving a token costs the lab at equal quality, before and after a change.
4. Whether AI assistance raises accepted improvements per researcher or per GPU-hour.

## What a small lab can use

| Do (our inference) | Evidence | Limit |
|---|---|---|
| Choose the strongest open base you can run | [2610.10478#C2](../../papers/2610.10478.md) | three bases, one far behind and two close; pretraining your own was not compared |
| Train on traces of a stronger model first | [2611.08453#C7](../../papers/2611.08453.md): 18.9% to 53.4% in one pass on a 4B model | math only; 20.8% on a 1.7B one |
| Then reinforcement learning, with a charge for tokens | [2612.35428#C4](../../papers/2612.35428.md), [2611.32131#C1](../../papers/2611.32131.md) | large models, no run without the charge beside it; an 8B one could be shortened less ([#C2](../../papers/2611.32131.md)) |
| Fix harness and cache before training | [2604.22750#C4](../../papers/2604.22750.md), [2612.15434#C2](../../papers/2612.15434.md) | part of the costs were imputed; the second is one pilot |
| Start at low effort, retry high when a check fails | [2610.34491#C6](../../papers/2610.34491.md): 88.6% against 83.0% at 17.4% lower cost | two attempts against one; against two it solves less; dearer for half the models |
| Report cost per solved task, on tasks kept out of training | [2612.09708#C3](../../papers/2612.09708.md), [2612.39507#C1](../../papers/2612.39507.md) | tests themselves can be wrong |

## Experiments worth running

1. **Follow the boards.** Run the script on fresh rows every month. It needs no GPU, and it tests whether the fall in cost
   per solved task goes on.
2. **Low effort first, on our own machine.** With Qwen2.5-Coder-0.5B and the tests as the check: one sample and more only
   after a failure, against a fixed number of samples. Measure tokens per solved problem. No training, minutes on the
   local GPU.
3. **Charge for tokens.** On one small model that writes out its reasoning, reinforcement learning with and without the
   charge, three seeds, scored by tokens per solved task on problems kept out of training. Qwen2.5-Coder answers without
   long reasoning, so it does not fit this claim. This needs a rented GPU and the go-ahead of whoever pays.
4. **Traces first, or not.** The same budget spent on traces alone, on reinforcement learning alone, and on both in turn.
   Also on a rented GPU.

## Method

The hypotheses H1 to H5 were committed before any paper of this topic was read. H6 was added after the challenge.

- **Finding.** Searches on alphaXiv, the web pages of the labs, METR and Epoch, and what the challengers brought in: nine
  papers and the two boards. The topic came out of a [count of research directions](../frontier-trends/README.md).
- **Reading and audit.** Every note written for this topic was audited against its paper by an agent that did not write
  it. The notes on 2610.00890, 2609.26457 and other earlier papers come from previous surveys of this base. Of 132 claims
  in 22 notes whose audit we counted, 59 were narrowed, corrected or removed, mostly because they reached further than the
  paper. This dossier was audited the same way, against the claims, the data and the web pages. That recomputed every
  number of the table and changed the Answer, the headings of H1, H2 and H5, and the list for small labs.
- **Challenge.** Five challengers: two for H2, who did not see each other, and one each for H1, H4 and H5. They kept H2
  from being favoured, corrected our reading of Epoch's index, and found the boards that weigh most on H5.
- **Filed and not read.** Two reading agents were stopped by a safety classifier before writing notes on eight papers
  about architecture and pretraining: 2512.02556 (DeepSeek-V3.2), 2512.24880 (mHC), 2612.36000, 2609.22978, 2511.21622,
  2611.24540, 2612.10008 and 2612.11484 (MiniMax-M4). We did not try again. No verdict rests on them. The challengers
  report that two of them, 2512.02556 and 2612.11484, state the share of compute that went to reinforcement learning,
  which bears on H2.
- **Kinds of source.** What labs say about their own models and costs is a claim by an interested party. The figures on
  Anthropic's accounts are secondhand. Most web pages were read by agents and not by the author of this dossier. GLM-5.3
  and Kimi K3.1 Pro are known only from their vendors' posts and the boards.
- **Limits.** Agents did the reading, the audits and the challenges, and no person has checked the verdicts. Most papers
  are preprints of 2026 with one run per arm. Values read off figures are marked in the notes.
- **Why it stopped.** The last round changed the reading of H5 and brought no new hypothesis with evidence of its own. H3
  and H6 are open. Next in line: the four questions above, starting with the monthly run of the boards.
