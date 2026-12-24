---
title: How frontier labs raised capability and held cost down in 2026
question: Through which means did Anthropic, OpenAI and DeepSeek make models more capable in 2026 while the price stayed low, and which of them can a small lab use?
updated: 2026-12-24
hypotheses:
  - id: H1
    says: Architecture and serving did it. Sparse experts, sparse attention, low precision, caching and speculative decoding cut the cost of a token, and the savings paid for larger models.
    rivals: [H2, H3, H5]
    predicts: Ablations at equal quality show large savings per token from these parts, and prices fall most where they were adopted.
    verdict: open
  - id: H2
    says: Post-training did it. Reinforcement learning and distillation from a larger model put more ability into a model of the same size and price.
    rivals: [H1, H3, H5]
    predicts: Models that share a base and a price differ widely in ability, and the compute of post-training is small next to that of pretraining.
    verdict: open
  - id: H3
    says: Better pretraining did it. Data, optimisers and training recipes give more ability for the same training compute.
    rivals: [H1, H2, H5]
    predicts: At equal training compute, new recipes match older models of several times the compute.
    verdict: open
  - id: H4
    says: AI doing AI research sped up all of the above.
    rivals: [H5]
    predicts: Measured, and not only self-reported, research output per researcher or per unit of compute rises after coding agents are adopted.
    verdict: open
  - id: H5
    says: The premise is partly wrong. The price of a token fell through cheaper hardware, scale and competition, while a task at the frontier uses many more tokens and costs as much or more.
    rivals: [H1, H2, H3]
    predicts: Cost per solved task at the frontier is flat or rising in 2026 although the price per token falls, and spending on compute grows as fast as ability.
    verdict: open
---

# How frontier labs raised capability and held cost down in 2026
