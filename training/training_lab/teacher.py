"""Repairs of failed programs by a larger model that can only be reached over an API.

It gives text and no probabilities, so nothing is learned from it token by token. It mends a program
that the model being trained got wrong, and what passes the tests becomes a target to imitate.

Requests go to one provider, because others serve the same model in other precisions, and only while
the author of the model allows training on its answers. The key is read from the environment.
"""

from __future__ import annotations

import http.client
import json
import os
import time
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from .config import ConfigError, registry

URL = "https://openrouter.ai/api/v1/chat/completions"
KEY = "OPENROUTER_API_KEY"
AT_ONCE = 64  # the graphics card waits meanwhile, so a whole step is asked together
TRIES = 8  # about two minutes of waiting in all
PASSING = (408, 409, 429, 500, 502, 503, 504, 520, 522, 524, 529)  # worth another try
UNANSWERED = 0.25  # share of a step above which the run would no longer be the planned one


def request(problem: str, code: str) -> str:
    return (
        f"Problem:\n{problem}\n\nThis program fails its tests:\n```python\n{code}\n```\n\n"
        "Repair it with as few changes as you can, and keep the rest as it is. Reply only with the "
        "complete program in one Python code block."
    )


class Teacher:
    """A client for one model of ``teachers`` in ``models.yaml``, and what it has cost."""

    def __init__(self, name: str, url: str = URL) -> None:
        self.key = os.environ.get(KEY, "")
        if not self.key:
            raise ConfigError(f"agent.teacher needs an OpenRouter key in {KEY}")
        self.model = registry("models")["teachers"][name]
        self.url = url
        self.spent: Counter[str] = Counter()

    def repair(self, failures: list[tuple[str, str]]) -> list[str | None]:
        """A reply for every problem and failed program, or None where none could be had."""
        if not failures:
            return []
        with ThreadPoolExecutor(AT_ONCE) as pool:
            replies = list(pool.map(lambda failure: self._ask(request(*failure)), failures))
        texts = []
        for reply in replies:
            usage = (reply or {}).get("usage") or {}
            self.spent["asked"] += 1
            self.spent["unanswered"] += reply is None
            self.spent["tokens_read"] += usage.get("prompt_tokens") or 0
            self.spent["tokens_written"] += usage.get("completion_tokens") or 0
            self.spent["dollars"] += usage.get("cost") or 0
            texts.append(None if reply is None else reply["choices"][0]["message"]["content"] or "")
        if texts.count(None) > UNANSWERED * len(texts):
            raise ConfigError(f"the teacher left {texts.count(None)} of {len(texts)} unanswered")
        return texts

    def record(self) -> dict[str, Any]:
        spent = {k: round(v, 4) if k == "dollars" else v for k, v in self.spent.items()}
        return {**self.model, **spent}

    def _ask(self, prompt: str) -> dict[str, Any] | None:
        body = {
            "model": self.model["id"],
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": self.model["max_tokens"],
            "reasoning": {"effort": self.model["effort"]},
            "provider": {
                "only": [self.model["provider"]],
                "allow_fallbacks": False,
                "require_parameters": True,
                "enforce_distillable_text": True,
            },
        }
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {self.key}"}
        for number in range(TRIES):
            if number:
                time.sleep(min(60, 2 ** (number - 1)))
            sent = urllib.request.Request(self.url, json.dumps(body).encode(), headers)  # noqa: S310
            try:
                with urllib.request.urlopen(sent, timeout=300) as answer:  # noqa: S310
                    reply = json.loads(answer.read())
            except urllib.error.HTTPError as error:
                if error.code not in PASSING:
                    detail = error.read().decode(errors="replace")[:300]
                    raise ConfigError(f"the teacher refused ({error.code}): {detail}") from error
                continue
            except (OSError, http.client.HTTPException, ValueError):
                continue
            # Trouble that starts after the reply has begun arrives as an ordinary answer.
            choices = reply.get("choices") or [{"error": True}]
            if not reply.get("error") and not choices[0].get("error"):
                return reply
        return None
