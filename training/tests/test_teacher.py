"""The teacher is replaced by a server on this machine; nothing is sent anywhere else."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from training_lab import teacher
from training_lab.config import ConfigError

NAME = "deepseek-v4.1-flash-1214"


def reply(text, **usage):
    return 200, {"choices": [{"message": {"content": text}}], "usage": usage}


@pytest.fixture
def ask(monkeypatch):
    """Start a teacher that gives these replies in turn, and note what it was sent."""
    monkeypatch.setenv(teacher.KEY, "secret")
    waits, sent, servers = [], [], []
    monkeypatch.setattr(teacher.time, "sleep", waits.append)

    def start(*replies):
        left = list(replies)
        lock = threading.Lock()

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                with lock:
                    sent.append((self.headers["Authorization"], body))
                    status, answer = left.pop(0) if len(left) > 1 else left[0]
                data = answer if isinstance(answer, bytes) else json.dumps(answer).encode()
                self.send_response(status)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *_):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return teacher.Teacher(NAME, f"http://127.0.0.1:{server.server_port}"), sent, waits

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


def test_what_is_sent_names_one_provider_that_allows_training(ask):
    one, sent, _ = ask(reply("fixed"))
    assert one.repair([("Add two numbers.", "def add(): pass")]) == ["fixed"]
    ((key, body),) = sent
    assert key == "Bearer secret"
    assert body["model"] == "deepseek/deepseek-v4.1-flash-1214"
    assert body["provider"]["only"] == ["deepseek"]
    assert body["provider"]["allow_fallbacks"] is False
    assert body["provider"]["enforce_distillable_text"] is True
    assert body["max_tokens"] == 8192
    text = body["messages"][0]["content"]
    assert "Add two numbers." in text
    assert "def add(): pass" in text


def test_cost_is_added_up_without_the_key(ask):
    one, _, _ = ask(reply("a", prompt_tokens=10, completion_tokens=5, cost=0.25))
    one.repair([("p", "c")] * 3)
    record = one.record()
    assert (record["asked"], record["tokens_read"], record["tokens_written"]) == (3, 30, 15)
    assert record["dollars"] == 0.75
    assert "secret" not in json.dumps(record)


@pytest.mark.parametrize(
    "trouble",
    [
        (429, {"error": {"code": 429}}),
        (503, b"busy"),
        (200, b"{"),
        (200, {"error": {"code": 502}}),
        (200, {"choices": [{"error": {"code": 502}, "message": {"content": "half"}}]}),
        (200, {"choices": []}),
    ],
)
def test_passing_trouble_is_tried_again(ask, trouble):
    one, sent, waits = ask(trouble, trouble, reply("fixed"))
    assert one.repair([("p", "c")]) == ["fixed"]
    assert len(sent) == 3
    assert waits == [1, 2]


@pytest.mark.parametrize("status", [400, 401, 402, 403, 404])
def test_a_refusal_ends_the_run_at_once(ask, status):
    one, sent, _ = ask((status, {"error": {"message": "no credit"}}))
    with pytest.raises(ConfigError, match="no credit"):
        one.repair([("p", "c")])
    assert len(sent) == 1


def test_a_reply_without_text_is_an_answer(ask):
    one, _, _ = ask(reply(None))
    assert one.repair([("p", "c")]) == [""]
    assert one.record()["unanswered"] == 0


def test_a_teacher_that_stays_away_ends_the_run(ask, monkeypatch):
    one, sent, _ = ask((503, b"busy"))
    monkeypatch.setattr(teacher, "UNANSWERED", 1.0)
    assert one.repair([("p", "c")]) == [None]
    assert len(sent) == teacher.TRIES
    monkeypatch.undo()
    monkeypatch.setattr(teacher, "TRIES", 1)
    with pytest.raises(ConfigError, match="1 of 1 unanswered"):
        one.repair([("p", "c")])


def test_nothing_failed_means_nothing_is_asked(ask):
    one, sent, _ = ask(reply("x"))
    assert one.repair([]) == []
    assert not sent


def test_a_missing_key_is_reported_before_training(monkeypatch):
    monkeypatch.delenv(teacher.KEY, raising=False)
    with pytest.raises(ConfigError, match=teacher.KEY):
        teacher.Teacher(NAME)
