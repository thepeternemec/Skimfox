"""Local channel discovery should never run a query."""

import json
import subprocess
import sys

import pytest

from agent_reach.runtime import cli, state


def test_module_entry_point_lists_a_compact_catalog():
    proc = subprocess.run(
        [sys.executable, "-m", "agent_reach", "channels", "--text"],
        text=True, capture_output=True, encoding="utf-8",
    )
    assert proc.returncode == 0, proc.stderr
    assert "github" in proc.stdout and "search" in proc.stdout and "youtube" in proc.stdout
    assert not proc.stdout.startswith("{")
    assert not state.exists()


def test_channels_json_filter_preserves_actions_and_usage(capsys):
    assert cli.main(["channels", "github"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert [ch["name"] for ch in result["channels"]] == ["github"]
    assert "agent-reach github search" in result["channels"][0]["actions"][0]["usage"]


@pytest.mark.parametrize("args", [["channels", "typo"], ["channels", "--typo"], ["channels", "web", "extra"]])
def test_channels_rejects_unknown_arguments(args, capsys):
    assert cli.main(args) == 1
    assert json.loads(capsys.readouterr().out)["error"]["code"] == "BAD_INPUT"


@pytest.mark.parametrize("args", [["channels", "github", "--text"], ["github", "--help"]])
def test_channel_help_lists_usable_commands(args, capsys):
    assert cli.main(args) == 0
    text = capsys.readouterr().out
    assert "agent-reach github search <query>" in text
    assert "agent-reach github read <target>" in text
    assert not state.exists()


def test_action_help_includes_flags_default_and_public_backend(capsys):
    assert cli.main(["linkedin", "jobs", "--help"]) == 0
    text = capsys.readouterr().out
    assert "--limit" in text and "default 5" in text
    assert "--timeout" in text and "120" in text
    assert "--backend" in text and "public-web" in text and "opencli" in text
    assert not state.exists()
