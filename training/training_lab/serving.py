"""Sampling from the vLLM server in ``serve/``, much faster than doing it in this process."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PureWindowsPath
from typing import Any

from .config import ConfigError
from .problems import Answer

# Only the first code block of an answer is ever judged, so sampling ends where that block does.
STOP = ["\n```\n"]
CHUNK = 32


class Unreachable(ConfigError):
    """The server gave no answer at all, which may pass."""


class Server:
    """A client for one vLLM server that holds the starting model and a few adapters."""

    def __init__(self, tokenizer: Any, url: str = "http://127.0.0.1:8077") -> None:
        self.tokenizer = tokenizer
        self.url = url

    def _call(self, path: str, body: dict[str, Any] | None = None, tries: int = 1) -> Any:
        for number in range(1, tries):
            try:
                return self._send(path, body)
            except Unreachable:
                time.sleep(5 * number)
        return self._send(path, body)

    def _send(self, path: str, body: dict[str, Any] | None) -> Any:
        data = None if body is None else json.dumps(body).encode()
        headers = {"Content-Type": "application/json"}
        request = urllib.request.Request(self.url + path, data, headers)  # noqa: S310
        try:
            with urllib.request.urlopen(request, timeout=900) as reply:  # noqa: S310
                text = reply.read().decode()
        except urllib.error.HTTPError as error:
            raise ConfigError(f"server refused {path}: {error.read().decode()[:500]}") from error
        except OSError as error:
            raise Unreachable(f"no server at {self.url}; start serve/start.sh ({error})") from error
        return json.loads(text) if text.startswith(("{", "[")) else text

    def check(self, model: str) -> str:
        """Refuse to sample from another model than the one being trained; return the version."""
        served = {entry["id"]: entry.get("root") for entry in self._call("/v1/models")["data"]}
        if served.get("base") != model:
            raise ConfigError(f"the server holds {served.get('base')}, but this run needs {model}")
        return f"vllm {self._call('/version')['version']}"

    def check_room(self, prompts: list[str], room: int) -> None:
        """Refuse prompts that leave less than ``room`` tokens, before anything is spent on them."""
        limit = self._call("/v1/models")["data"][0]["max_model_len"]
        longest = max((len(self.encode(prompt)) for prompt in prompts), default=0)
        if longest + room > limit:
            raise ConfigError(
                f"the longest prompt has {longest} tokens and needs {room} more, but the server "
                f"takes {limit}; raise --max-model-len in serve/start.sh"
            )

    def load(self, name: str, folder: Path) -> None:
        """Serve the adapter in ``folder`` as ``name``, replacing an earlier one of that name."""
        body = {"lora_name": name, "lora_path": server_path(folder), "load_inplace": True}
        self._call("/v1/load_lora_adapter", body, tries=3)

    def unload(self, name: str) -> None:
        self._call("/v1/unload_lora_adapter", {"lora_name": name})

    def encode(self, prompt: str) -> list[int]:
        message = [{"role": "user", "content": prompt}]
        text = self.tokenizer.apply_chat_template(
            message, tokenize=False, add_generation_prompt=True
        )
        return self.tokenizer(text, add_special_tokens=False)["input_ids"]

    def tokens(self, text: str) -> tuple[int, ...]:
        """An answer that was written elsewhere, in the tokens of this model."""
        return tuple(self.tokenizer(text, add_special_tokens=False)["input_ids"])

    def sample(
        self,
        prompts: list[str],
        *,
        samples: int,
        temperature: float,
        top_p: float,
        max_new_tokens: int,
        adapter: str | None = None,
        stop: list[str] | None = None,
    ) -> list[list[Answer]]:
        """Draw ``samples`` answers per prompt from the starting model, or from an adapter."""
        settings = {
            "model": adapter or "base",
            "n": samples,
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": max_new_tokens,
            "stop": STOP if stop is None else stop,
            "include_stop_str_in_output": True,
            "return_token_ids": True,
        }

        def ask(start: int) -> list[list[Answer]]:
            ids = [self.encode(prompt) for prompt in prompts[start : start + CHUNK]]
            reply = self._call("/v1/completions", {**settings, "prompt": ids}, tries=3)
            answers = [
                Answer(
                    choice["text"],
                    len(choice["token_ids"]),
                    choice["finish_reason"] == "stop",
                    tuple(choice["token_ids"]),
                )
                for choice in sorted(reply["choices"], key=lambda choice: choice["index"])
            ]
            if len(answers) != len(ids) * samples:
                raise ConfigError("the server returned the wrong number of answers")
            return [answers[i : i + samples] for i in range(0, len(answers), samples)]

        with ThreadPoolExecutor(16) as pool:
            groups = pool.map(ask, range(0, len(prompts), CHUNK))
            return [group for part in groups for group in part]


def server_path(folder: Path) -> str:
    """The same folder as the server sees it, which on Windows runs inside WSL."""
    path = PureWindowsPath(folder)
    if not path.drive:
        return folder.as_posix()
    return f"/mnt/{path.drive[0].lower()}{path.as_posix()[2:]}"
