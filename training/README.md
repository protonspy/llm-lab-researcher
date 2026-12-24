# Training workflow

One way to carry out every training run in this lab, on Qwen2.5-Coder unless a claim needs something
else. An experiment says what is tested and decides what the numbers mean; this folder makes sure two
numbers can be compared.

## A run

```
measure → [ sample → judge → train → measure ] × rounds → test
```

1. The starting model is scored on the development set.
2. Each round builds training pairs, from reference solutions or from the model's own samples, trains a
   LoRA adapter on them, and scores the result.
3. After the last round, the starting model and the final one are scored on the test set, once.

Answers are judged by running their tests. Beside the pass rate, every score keeps `solved_by_any` (at
least one of the samples passes), `distinct` (how many samples differ in more than layout), the length
in tokens, and `cut_off` (answers stopped by the length limit).

## Use

You need an NVIDIA GPU, [uv](https://docs.astral.sh/uv/), and Docker running. From this folder:

```
docker pull python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14
uv sync

cp configs/sft.yaml ../experiments/<slug>/              # after writing the plan in its README.md
uv run train check ../experiments/<slug>/sft.yaml       # every setting, defaults included
uv run train run ../experiments/<slug>/sft.yaml --smoke # every stage on 8 problems; scores mean nothing
uv run train run ../experiments/<slug>/sft.yaml --seed 0
uv run train compare <slug>                             # all runs side by side, with the spread
```

Commit the plan and the config before the first real run: the result records the commit, and whether
anything was uncommitted. Models go to the Hugging Face cache; set `HF_HOME` to move it to a larger disk.

| Written to | What | In Git |
|---|---|---|
| `experiments/<slug>/results/<name>-s<seed>.json` | scores, settings, commit, model and data revisions, package versions | yes |
| `experiments/<slug>/runs/<name>-s<seed>/` | adapters, and every answer with its verdict | no |
| `.lab/smoke/` | everything a smoke run writes | no |

## Methods

| Template | Training data | Outside signal |
|---|---|---|
| [`sft`](configs/sft.yaml) | reference solutions | the solutions |
| [`self-distill`](configs/self-distill.yaml) | the model's own samples, unfiltered | none |
| [`self-distill-anchored`](configs/self-distill-anchored.yaml) | its own samples that pass their tests, over five rounds | the tests |

The next two sample from a server instead of in the training process, which is several times faster and lets
the samples come from the model as it is at every step:

| Template | What is learned or changed | Outside signal |
|---|---|---|
| [`online`](configs/online.yaml) | weights, one step per batch of fresh samples | set by `verdict`: all tests, all tests after `mend`, the one in the prompt, or a shuffled placebo |
| [`search`](configs/search.yaml) | the instruction added to every problem; weights stay | the tests of `acecode-select` |
| [`agent`](configs/agent.yaml) | the settings of a coding harness, the weights, or both in turns | all tests, on training problems |

`online` learns in one of three ways. `passing` imitates accepted answers. `group` also moves away from the rejected
answers to the same problem, as GRPO does. `hint` imitates the starting model after it was shown an accepted
answer. All three see the same problems in the same order for the same seed, so they differ in that alone.
`instructed: true` draws the samples with the harness instruction and learns them without it.

Both score a model in three ways, each at the temperature that suits it on the development set: `single`, one
answer; `several`, where the harness hands in the first of eight answers that passes the test shown in the
prompt; and `wide`, eight answers at the temperature that reaches most problems, to count those solved at least once. Results keep every problem's outcome, so that arms can be compared problem by problem.

`agent` is about a model that makes several calls at one problem: it writes a program, the harness cleans it up and runs the shown
test, and while that fails the model is called again. A round first makes `agent.edits` tries at a better harness, which the model
itself proposes as changes to five settings, and then `method.steps` training steps inside the harness of the moment. An edit is kept
only if it gains more than its standard error on problems that played no part in choosing it. `spent` in the result counts every
attempt, those for testing edits included, so that arms can be given the same budget. Set `edits` or `steps` to 0 for one half alone.
The final weights and the final harness are also scored apart, and `agent.swap` compares edits by the trained and the starting model.
A run that is cut short leaves what it had in `partial.json` in its work folder, but cannot be resumed.

With `learn: repair` and `agent.teacher` an agent learns from a larger model instead of from its reward. The teacher, one of `teachers` in
[`models.yaml`](models.yaml), is asked over OpenRouter to repair every program that failed, and a repair that passes all tests is
imitated. It needs a key in `OPENROUTER_API_KEY`, and **every run costs money**, smoke runs too. `teacher` in the result holds what was asked and paid.
Requests refuse models whose author does not allow training on their answers.

In `online` and `search` runs every answer is also judged after `mend` has put the usual imports in front and dropped all but its definitions
(`mended`). Compare both before crediting a gain to better programming: the 0.5B model often copies type hints
without importing their names, and in a pilot most of what training added was that one line. `verdict: mended` trains
on the second verdict.

`method.restart: true` trains a fresh copy of the starting model in every round, on the previous
round's samples. That separates a teacher that got better at teaching from a student that was simply
trained for longer.

The baseline "same model, more samples at inference" needs no run of its own: it is `solved_by_any`
of the starting model.

## The sampling server

[`serve/`](serve/) runs vLLM, on Linux or in WSL, with its own locked environment:

```
bash serve/start.sh      # Qwen2.5-Coder-0.5B-Instruct on 127.0.0.1:8077; other models as arguments
```

In WSL the first start needs `gcc` and `libc6-dev`. The server listens on this machine only and accepts new adapters
while it runs, so do not expose its port. Runs refuse to start if it holds another model than the one they train.

Measured with `0.5b-instruct` on an RTX 3060 (12 GB): about 4,800 tokens/s with 256 answers at a time, against 2,250 in
the training process; 512 at a time was slower. The server takes about 5 GB and training 2 to 4 GB beside it.

## Models

`uv run train models` lists them; [`models.yaml`](models.yaml) pins each to a commit. The default is
`1.5b-instruct`. Use a base model when the claim is about learning something new, because an instruct
model may already have the behaviour and only need it drawn out. The 3B models are not under
Apache 2.0, unlike the rest.

Measured with `1.5b-instruct` on an RTX 3060 (12 GB) that other programs were also using, over a few
steps, with the default batch sizes:

| | Sampling | Training step | Peak memory while training |
|---|---|---|---|
| 16-bit | 240 tokens/s | 8 to 9 s | 8.8 GB |
| `four_bit: true` | 185 tokens/s | 4 to 5 s | 4.7 GB |

Step times include loading the model, so they are upper bounds; 16-bit was probably slower for lack of room
beside the other programs. From these, expect roughly an hour per seed for `sft` and several for
`self-distill-anchored`. Set `four_bit: true` for 7B on such a card; that size has not been tried here.

## Rules the code enforces

- A dataset is for training, development or testing, as [`datasets.yaml`](datasets.yaml) says, and
  is refused anywhere else. A problem that appears both in training and in evaluation stops the run.
- Generated code runs only in a container without network or privileges, with a small scratch area, or
  in the jail described below. The result records which.
- An answer passes only if its program reaches the end of its tests. Exiting early does not count.
- A run needs a plan, and never overwrites an earlier result.
- On Windows a run keeps the computer awake until it ends. Programs judged while it falls asleep would time out.
- Models load without the kernels that Transformers would otherwise download, unpinned, from the Hub.

## Without Docker, on a rented machine

A RunPod Pod is itself a container and cannot start another. With `SANDBOX=jail` programs are judged by
[`jail.py`](training_lab/jail.py) instead. Each gets a user of its own, sees only the Python installation, system libraries and
tools, and its own empty folder, and cannot connect to anything outside. If the kernel or the container forbids one of these locks,
nothing runs. The jail is never chosen on its own, and all runs of a comparison should use the same judge.

It needs Linux 5.13 or later on x86-64, root, and a Python that other users may read, which one in `/root` is not. Keep that Python off
volumes that everybody may write to. Leave 9 GB of memory free for the twelve programs that run at a time, at 768 MB each. With less, programs that
fill the memory can hold up the time limit:

```
export SANDBOX=jail UV_PYTHON_INSTALL_DIR=/opt/python HF_HOME=/workspace/hf
uv sync
uv run pytest tests/test_jail.py    # attacks the jail on this very machine; do not go on if it fails
```

On 2026-12-24 Docker and the jail judged 1,200 programs that other models wrote for the `acecode-hard` problems, twice, in 19 and
15 seconds. They agreed on all but two, of which 686 or 687 passed. Those two draw their answer at random, and Docker does not agree with
itself on them either. That was in a container on our own computer, with a 6.18 kernel. It has not been tried on a rented machine. `platform` in the result holds the
kernel, on which the strength of the locks depends.

## What to watch for

- Answers cut off by the length limit count as wrong in training (except in the shuffled placebo, and where `mend` can read them), so training on the model's own samples also
  favours short answers. When `cut_off` falls and the pass rate rises together, the gain may be brevity.
  Raise `max_new_tokens` until `cut_off` is near zero before trusting a comparison.
- Qwen2.5-Coder may have seen MBPP and HumanEval in pretraining. Compare a model with its own starting
  point, and do not read the absolute scores as ability. The overlap check only finds matching
  problems between the sets here; it cannot see what the model was pretrained on.
- The sandbox contains careless programs, not a model that learns to cheat: an answer can exit with the
  status that means success. Read some passing answers before believing a large gain from
  `keep: passing`.
- Sampling on a GPU is not bit for bit repeatable across hardware or batch sizes. Seeds make runs
  independent, not identical.

## Adding to it

- **A dataset:** an entry in `datasets.yaml` with its commit and use, and a function in
  `training_lab/problems.py` that turns a row into a prompt, a reference and tests.
  Run its reference solutions through the sandbox first, so that a failure is the answer's and not the
  judge's. All 1,128 of MBPP and HumanEval pass, but `mbpp/123` takes 3 of its 4 seconds and can fail on a busy machine. Of AceCode, whose tests a model wrote, 3 of the 696 used
  for selection, development and testing fail.
- **A method:** a setting in `Method` and its branch in `training_pairs` (`training_lab/loop.py`), with a
  test and a template in `configs/`. A method that takes a step per batch belongs in `lessons`
  (`training_lab/online.py`), and one with its own loss beside `Learner` in `training_lab/modeling.py`.

Checks: `uv run ruff format --check && uv run ruff check && uv run pytest`. The tests need no GPU, and
the tests of the sandbox and the jail are skipped without Docker.
