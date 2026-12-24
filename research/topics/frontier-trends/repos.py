"""Measure how alive the repositories of this topic are, because stars only measure attention.

One GraphQL call through the `gh` command. Repositories that moved or do not exist are printed, not
dropped in silence.

Usage: uv run python research/topics/frontier-trends/repos.py
"""

from __future__ import annotations

import csv
import json
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

GROUPS = {
    "training": """
        verl-project/verl THUDM/slime radixark/miles PrimeIntellect-ai/prime-rl areal-project/AReaL
        rllm-org/rllm NovaSky-AI/SkyRL OpenPipe/ART huggingface/trl NVIDIA-NeMo/RL
        OpenRLHF/OpenRLHF unslothai/unsloth baidu-baige/LoongSage microsoft/agent-lightning
        meta-pytorch/torchforge thinking-machines-lab/tinker-cookbook allenai/open-instruct
        allenai/OLMo-core KellerJordan/Muon KellerJordan/modded-nanogpt karpathy/nanochat
        Gen-Verse/OpenClaw-RL""",
    "environments": """
        PrimeIntellect-ai/verifiers NVIDIA-NeMo/Gym meta-pytorch/OpenEnv
        harbor-framework/harbor laude-institute/terminal-bench SWE-bench/SWE-bench
        SWE-Gym/SWE-Gym R2E-Gym/R2E-Gym xlang-ai/OSWorld kubernetes-sigs/agent-sandbox
        UKGovernmentBEIS/inspect_ai""",
    "harness": """
        SWE-agent/mini-swe-agent deepseek-ai/deepseek-harness openai/codex anomalyco/opencode
        badlogic/pi-mono OpenHands/OpenHands xai-org/grok-build microsoft/FreeHand
        block/goose stanford-iris-lab/meta-harness gepa-ai/gepa stanfordnlp/dspy
        microsoft/SkillOpt anthropics/skills agentskills/agentskills
        modelcontextprotocol/modelcontextprotocol""",
    "agents": """
        karpathy/autoresearch hindsightai/hindsight mem0ai/mem0 letta-ai/letta
        browser-use/browser-use langchain-ai/langgraph SakanaAI/AI-Scientist-v2""",
    "papers": """
        hexuan21/MemoryTax microsoft/SMAT modal-projects/parallel-agent-teams-scaling
        Yueeeeeeee/MRPD vicky157/grpo-validation Yifan-Lan/Skill-Transfer
        rrrrr4788/skillsbench-lift-reanalysis aim-uofa/MOPD-Bench tradertanmay/measure-then-revise
        tejasvi/self-improving-agents-textbook-baselines YichenZW/opd-generalization.github.io""",
}
FIELDS = """nameWithOwner stargazerCount createdAt isArchived licenseInfo { spdxId }
    latestRelease { tagName publishedAt }
    defaultBranchRef { target { ... on Commit { committedDate
        recent: history(since: "%s") { totalCount } } } }"""


def main() -> None:
    since = (datetime.now(UTC) - timedelta(days=90)).strftime("%Y-%m-%dT00:00:00Z")
    names = [(group, name) for group, text in GROUPS.items() for name in text.split()]
    parts = []
    for i, (_, name) in enumerate(names):
        owner, repo = name.split("/")
        parts.append(f'r{i}: repository(owner: "{owner}", name: "{repo}") {{ {FIELDS % since} }}')
    answer = subprocess.run(  # noqa: S603  (fixed command, no shell)
        ["gh", "api", "graphql", "-f", f"query=query {{ {' '.join(parts)} }}"],  # noqa: S607
        capture_output=True,
        encoding="utf-8",
        check=False,  # gh fails when a single repository is missing, and still prints the others
    )
    data = json.loads(answer.stdout)["data"]
    rows = []
    for i, (group, name) in enumerate(names):
        found = data.get(f"r{i}")
        if not found:
            print(f"not found: {name}")
            continue
        head = (found["defaultBranchRef"] or {}).get("target") or {}
        release = found["latestRelease"] or {}
        rows.append(
            {
                "group": group,
                "repository": found["nameWithOwner"],
                "stars": found["stargazerCount"],
                "created": found["createdAt"][:10],
                "last_commit": head.get("committedDate", "")[:10],
                "commits_90_days": head.get("recent", {}).get("totalCount", 0),
                "release": release.get("tagName", ""),
                "released": (release.get("publishedAt") or "")[:10],
                "license": (found["licenseInfo"] or {}).get("spdxId", "none"),
                "archived": found["isArchived"],
            }
        )
    rows.sort(key=lambda row: (row["group"], -row["commits_90_days"]))
    path = Path(__file__).with_name(f"repos-{datetime.now(UTC):%Y-%m-%d}.csv")
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} repositories in {path.name}")


if __name__ == "__main__":
    main()
