---
name: training-experiment
description: Turn a claim from the research base into a small, honest training experiment in Python, and record its result back into the evidence graph. Use it whenever the user wants to reproduce a paper, test a training idea, plan or run a fine-tuning, distillation or RL workflow, choose baselines or an evaluation, or asks whether a result would hold on their own setup.
compatibility: Needs uv and a research base. Training itself needs whatever GPU the plan states.
---

# Training experiment

The product is `experiments/<slug>/`: a plan written before the run, Python that carries it out, and a
result linked to the claim it tests. Writing the plan first is the point. Once you have seen the
numbers, every threshold looks reasonable.

Run the engine as `uv run lab` inside the llm-lab-researcher repository, or as
`uvx --from git+https://github.com/protonspy/llm-lab-researcher lab` elsewhere.

## 1. Pick the claim

`lab search "<idea>" --kind claim`, then `lab show <claim>`. Prefer a disputed or single-source claim
(`lab tensions`, `lab gaps`): confirming what three groups already found teaches little. Look for released
code with alphaXiv `get_paper_code` before writing your own.

## 2. Write the plan

`experiments/<slug>/README.md`:

```markdown
---
title: <what is being tested>
status: proposed                 # proposed, running, done
tests: ["2601.20802#C1"]
---

## Hypothesis        one sentence that could turn out false
## Decision rule     the metric and threshold that count as support, and as contradiction
## Setup             model, data, steps, optimiser, seeds, evaluation
## Baselines         the simplest thing that might explain the effect, given equal compute and tuning
## Cost              GPU type and hours, for one seed and for the whole plan
## Result            empty until it has run
```

The decision rule protects only what it names. Fix the metric, the threshold, the data, the subset and what will be left
out, and say how many variants will be tried. Then:

- Log every variant you run, the abandoned ones too. The best of twenty looks good by chance. Correct for the count, or
  confirm the winner once on data that played no part in choosing it. After a wide search, do both.
- Let a script apply the rule to the results, and put the rule in front of whoever writes the report. In one study the
  rule an agent had written never reached that step, and its false claims did not fall.
- A strict test also misses real effects that are weak. Report "not detected", with the smallest effect this run could
  have shown, and not "no effect".

Baselines decide what the experiment can teach. For any self-improvement or distillation claim include
the unmodified model, the same model with more samples at inference, and plain fine-tuning on the same
data. Many reported gains disappear against one of the three.

Tell the user the cost, and wait for their agreement before starting a run that uses paid or shared compute.

## 3. Build it small

Inside the llm-lab-researcher repository, use the workflow in `training/` and read its README first. It
defaults to Qwen2.5-Coder and already pins revisions, separates training from evaluation data, runs
generated code in a sandbox and records what a run needs to be repeated:

```
cd training
cp configs/<template>.yaml ../experiments/<slug>/<run>.yaml   # one file per method compared
uv run train check ../experiments/<slug>/<run>.yaml
uv run train run ../experiments/<slug>/<run>.yaml --smoke     # every stage, in minutes
uv run train run ../experiments/<slug>/<run>.yaml --seed 0    # then seeds 1 and 2
uv run train compare <slug>                                   # the table for ## Result
```

Commit the plan and the configs before the first real run, so that the recorded commit describes it.
A method the workflow lacks is added there, with a test, not in a script of its own: two methods can
only be compared when everything around them is the same.

Elsewhere, or for a task the workflow does not cover:

- Python run with `uv`, with dependencies declared in the script header or in the experiment's own
  `pyproject.toml`, and the lock file committed.
- One config file per run. Record the seed, model revision, dataset revision and Git commit with
  the results. Without those four a run cannot be repeated.
- Check the documentation of the training library for the current API rather than writing it from memory.
- First overfit a handful of examples, then run a few steps end to end including evaluation. Most
  failures are plumbing, and that shows them for the price of minutes.
- Large outputs go to `experiments/<slug>/runs/`, which Git ignores. Commit the metrics and the config.

## 4. Guard the measurement

- Keep the evaluation set out of training, including out of data the model generated for itself.
- At least three seeds before calling a difference real; report the spread, not the best run.
- Watch what a single score hides: diversity of samples, output length, and performance on a task the
  training should not have touched.
- For iterated methods, plot every round. A gain in round one says nothing about round five.

## 5. Record it

Fill in `## Result` with the numbers and the spread, set `status: done` and `outcome:` to `supports`,
`contradicts` or `inconclusive` according to the decision rule you wrote beforehand, and run `lab check`.
If you deviated from the plan, say where. Give whoever reviews the result the configs, logs and code along with the
text: in one study an auditor told which flaw to look for caught 79% with logs and code, and 50% from the paper alone.
An inconclusive or negative result is worth as much here as a positive one, because the next plan starts from it.
