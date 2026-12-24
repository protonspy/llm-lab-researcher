---
title: The main trend in AI research, and the most promising one
question: Which direction is AI research moving into fastest, and which has the best evidence that it will keep paying off?
updated: 2026-12-24
hypotheses:
  - id: H1
    says: The main line is agents trained by reinforcement learning in environments that check the result.
    rivals: [H2, H3, H4, H5]
    predicts: Papers on it are among the most numerous and still grow faster than language model papers as a whole, and its gains hold on tasks outside the training environments.
    verdict: open
  - id: H2
    says: The main line has moved to systems that improve themselves, by rewriting their own harness, data, training or research process.
    rivals: [H1, H5]
    predicts: It grows faster than agent training in 2026, and its gains hold against the same compute spent on plain search or retries.
    verdict: open
  - id: H3
    says: The most promising line is models that keep learning after deployment, through memory, test-time training or continual learning.
    rivals: [H1, H2]
    predicts: It grows faster than the field, and learned updates beat a long context or retrieval at equal cost on tasks that arrive over time.
    verdict: open
  - id: H4
    says: The centre is moving away from text, to world models and models that act in the physical world.
    rivals: [H1, H2]
    predicts: World models and robot policies grow faster than language agents, and transfer to real robots or new environments is shown by more than one group.
    verdict: open
  - id: H5
    says: There is no new direction. The names change, and the gains come mostly from more compute at training and test time and from better data.
    rivals: [H1, H2, H3, H4]
    predicts: Where compute, samples and the starting model are matched, the gains of the named methods shrink to a small part.
    verdict: open
---

# The main trend in AI research, and the most promising one

**Narrowed on 2026-12-24, before any paper was read for it.** The question became [how frontier labs raised capability and held
cost down in 2026](../capability-and-cost-2026/README.md). The five hypotheses here stay open: only a count was made, and a
count shows where papers go and not which direction is right.

## What was counted

[`count.py`](count.py) looks up fixed words in the titles and abstracts of arXiv papers known to OpenAlex. The words were chosen before
counting. The last column divides the growth of a direction by the growth of all language model papers (from 8,425 to 18,239),
so 1.0 means that it kept its share.

| Direction | Oct–Dec 2025 | Oct–Dec 2026 | Change in share |
|---|---|---|---|
| Self- and on-policy distillation | 14 | 294 | 9.7 |
| Diffusion language models | 23 | 218 | 4.4 |
| Agent harness | 106 | 821 | 3.6 |
| Vision-language-action models | 169 | 1,278 | 3.5 |
| Automated research | 34 | 244 | 3.3 |
| World models | 212 | 1,486 | 3.2 |
| Agent memory | 48 | 237 | 2.3 |
| RL for reasoning | 209 | 998 | 2.2 |
| Test-time training | 18 | 78 | 2.0 |
| Language agents | 1,574 | 5,725 | 1.7 |
| Reward hacking | 38 | 133 | 1.6 |
| Video generation | 312 | 802 | 1.2 |
| Continual learning of language models | 37 | 94 | 1.2 |
| Interpretability | 68 | 146 | 1.0 |
| Test-time compute | 102 | 155 | 0.7 |

Language agents are by far the largest direction counted and still gain share. The steepest growth is in small directions with a
recent name, and part of it is the name spreading: a paper that did the same thing in 2025 without the word is not counted.
RL for reasoning stopped growing within 2026 (1,009 papers in April to June, 998 in October to December).

**Limits.** The service refused some requests, so two directions lack a figure and are left out: agents trained by RL (447
papers in the last window) and self-improvement (281 in April to June 2026, against 84 in October to December 2025).
OpenAlex may know recent papers less completely. World models, vision-language-action, video generation, RL for reasoning, automated research,
test-time training, diffusion language models and reward hacking are counted without requiring a word for language models, so their column compares growth and not a true share.
