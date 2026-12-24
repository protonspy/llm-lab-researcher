---
title: Training a small model that improves its own harness and weights
question: When a small model improves both its harness and its weights, which of the two carries the gain, and does doing both in a loop beat the same budget spent on one?
updated: 2026-12-23
hypotheses:
  - id: H1
    says: Harness and weights fix different failures, so their gains add up.
    rivals: [H2, H3]
    predicts: The harness adds as much on trained weights as on the original ones, and both together beat the better of the two at equal samples.
    verdict: open
  - id: H2
    says: Harness and weights are substitutes. Training absorbs what the harness supplied.
    rivals: [H1, H3]
    predicts: After training on what the harness produced, the model with a plain prompt reaches the score of the original model with the harness, and the harness then adds much less than before.
    verdict: open
  - id: H3
    says: What a harness adds is mostly more samples and lucky selection, and a small model cannot write a better harness for itself.
    rivals: [H1, H2]
    predicts: On problems not used for selection, edits written by the model after seeing its failures do no better than edits written blind, and neither beats the starting harness given the same number of samples.
    verdict: open
  - id: H4
    says: Learning from failures matters, so reinforcement learning beats training on verified successes at equal samples.
    rivals: [H5]
    predicts: At the same prompts, samples and reward, GRPO beats fine-tuning on the passing samples, also when both are sampled at their own best temperature.
    verdict: open
  - id: H5
    says: At this size every method mostly sharpens the model, making likely answers likelier.
    rivals: [H4]
    predicts: The gain shrinks to near zero against the original model at its own best temperature, and problems solved at least once in many samples do not increase.
    verdict: open
  - id: H6
    says: A better model is also a better improver, so the loop is recursive.
    rivals: [H3]
    predicts: With the solver held fixed, harness edits proposed by the trained model beat those proposed by the original one.
    verdict: open
---

# Training a small model that improves its own harness and weights

When a small model improves both its harness and its weights, which of the two carries the gain, and does doing both
in a loop beat the same budget spent on one?
