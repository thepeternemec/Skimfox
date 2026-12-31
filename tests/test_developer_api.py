"""A developer can discover and run real actions without parsing console output."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from skimfox.channels import get_channel, github
from skimfox.runtime import cli, state


def test_catalog_is_shared_with_cli_and_safe_to_edit(capsys):
    from skimfox.api import list_channels

    catalog = list_channels()
    assert cli.main(["channels"]) == 0
    assert catalog == json.loads(capsys.readouterr().out)["channels"]
    catalog[0]["actions"].clear()
    assert list_channels()[0]["actions"]
    assert not state.exists()


def test_run_uses_requested_backend_and_normalizes_arguments(monkeypatch, capsys):
    from skimfox.api import run

    def search(path, timeout):
        assert path == "/search/repositories?q=hello+world&per_page=2"
        # Subtracting monotonic timestamps can add a rounding error within one clock tick.
        assert 0 < timeout <= 5 + 1e-9
        return b'{"items": [{"full_name": "demo/hello"}]}'

    monkeypatch.setattr(github, "_api_get", search)
    env = os.environ.copy()
    result = run("github", "search", query=" hello world ", limit="2", backend="github-api", timeout=5)
    assert result["ok"] and result["backend"] == "github-api"
    assert result["items"][0]["title"] == "demo/hello"
    assert result["meta"]["attempts"] == [{"backend": "github-api", "result": "ok"}]
    assert capsys.readouterr().out == ""
    assert dict(os.environ) == env


@pytest.mark.parametrize("channel,action,params", [
    ("missing", "search", {}),
    ("github", "typo", {}),
    ("github", "search", {"query": "q", "limit": 0}),
    ("github", "search", {"query": "q", "backend": "missing"}),
    ("github", "search", {"query": "q", "timeout": 0}),
])
def test_bad_calls_return_errors_before_io(channel, action, params):
    from skimfox.api import run

    result = run(channel, action, **params)
    assert result["ok"] is False
    assert result["channel"] == channel and result["action"] == action
    assert result["error"]["code"] == "BAD_INPUT"
    assert result["items"] == [] and result["meta"]["attempts"] == []
    assert not state.exists()


def test_read_uses_the_same_site_routing_as_cli(monkeypatch):
    from skimfox.api import read

    def get(path, timeout, accept=None):
        if path == "/repos/demo/hello/readme":
            return b"Hello from the README"
        assert path == "/repos/demo/hello"
        return b'{"full_name": "demo/hello"}'

    monkeypatch.setattr(github, "_api_get", get)
    result = read("https://github.com/demo/hello", backend="github-api")
    assert result["channel"] == "github" and result["action"] == "read"
    assert result["items"][0]["text"] == "Hello from the README"


def test_read_rejects_empty_urls():
    from skimfox.api import read

    assert read("   ")["error"]["code"] == "BAD_INPUT"
    assert not state.exists()


def test_run_accepts_a_channel_instance_with_its_own_deadline():
    from skimfox.api import Action, Channel, Param, make_item, run

    class Demo(Channel):
        name = "demo"
        actions = (Action("echo", "Echo text", (Param("text", "message"),),
                          (("local", "echo"),), timeout=120),)

        def can_handle(self, url):
            return False

        def echo(self, *, text, timeout):
            return [make_item(text=text, raw={"remaining": timeout})]

    item = run(Demo(), "echo", text=" hello ")["items"][0]
    assert item["text"] == "hello" and 30 < item["raw"]["remaining"] <= 120
    assert get_channel("demo") is None


def test_offline_example_runs_as_documented():
    script = Path(__file__).resolve().parents[1] / "examples" / "books.py"
    result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "The Time Machine" in result.stdout
    # Trying the tutorial before setup must not create an installation ledger.
    assert not state.root().exists()


def test_books_example_honors_limits_and_validates_input():
    from examples.books import BooksChannel
    from skimfox.api import run

    books = BooksChannel()
    result = run(books, "search", query="wells", limit=2)
    assert [item["title"] for item in result["items"]] == ["The Time Machine", "The War of the Worlds"]
    assert run(books, "search", query="Atlas")["items"] == []
    assert run(books, "search", query="Wells", limit=0)["error"]["code"] == "BAD_INPUT"
