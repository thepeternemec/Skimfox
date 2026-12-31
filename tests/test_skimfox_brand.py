"""Public Skimfox entry points and compatibility with existing user data."""

import json
import subprocess
import sys
from importlib.metadata import distribution
from pathlib import Path


def test_skimfox_owns_both_console_commands():
    package = distribution("skimfox")
    entries = {e.name: e.value for e in package.entry_points if e.group == "console_scripts"}
    assert entries["skimfox"] == entries["agent-reach"] == "skimfox.cli:main"
    assert "Skimfox" in package.metadata["Summary"]
    urls = package.metadata.get_all("Project-URL")
    assert urls and all("thepeternemec/Skimfox" in url for url in urls)


def test_both_module_names_share_the_same_catalogue():
    def invoke(module, *args):
        return subprocess.run(
            [sys.executable, "-m", module, *args], check=True, capture_output=True, encoding="utf-8"
        ).stdout

    assert invoke("skimfox", "--help").startswith("Skimfox")
    assert invoke("skimfox", "--version") == invoke("skimfox", "version")
    old = json.loads(invoke("agent_reach", "channels"))
    current = json.loads(invoke("skimfox", "channels"))
    assert current == old
    for channel in current["channels"]:
        for action in channel["actions"]:
            assert action["usage"].startswith("skimfox ")
    assert json.loads(invoke("agent_reach.cli", "version")) == json.loads(invoke("skimfox", "version"))


def test_previous_python_api_and_extension_types_still_work():
    from agent_reach import __version__ as previous_version
    from agent_reach.api import list_channels, read, run
    from agent_reach.channels.base import Action, Channel, Param
    from agent_reach.runtime.result import make_item
    from skimfox import __version__, api

    assert __version__ == previous_version
    assert (run, read, list_channels) == (api.run, api.read, api.list_channels)
    assert (Action, Channel, Param, make_item) == (api.Action, api.Channel, api.Param, api.make_item)


def test_existing_settings_stay_in_place_and_old_instructions_are_preserved(monkeypatch):
    from skimfox.runtime import manage, state

    assert state.root() == Path.home() / ".agent-reach"
    monkeypatch.setattr(manage, "linked_agents", lambda: {})
    old = Path.home() / ".agents" / "skills" / "agent-reach" / "SKILL.md"
    old.parent.mkdir(parents=True)
    old.write_text("custom instructions")
    manage.place_skill()
    state.mutate(lambda data: data["skill"].setdefault("files", {}).update({str(old.parent): [str(old)]}))
    assert old not in manage._skill_uninstall_targets()
    assert old.read_text() == "custom instructions"
    assert manage.skill_dir().name == "skimfox"
    for lang in ("en", "zh"):
        skill = manage.render_skill(lang)
        assert "name: skimfox" in skill
        assert "https://github.com/thepeternemec/Skimfox" in skill


def test_new_language_preference_wins_over_the_legacy_name(monkeypatch):
    from skimfox.runtime import manage

    monkeypatch.setenv("AGENT_REACH_LANG", "zh")
    monkeypatch.setenv("SKIMFOX_LANG", "en")
    assert manage.render_skill() == manage.render_skill("en")
    monkeypatch.delenv("SKIMFOX_LANG")
    assert manage.render_skill() == manage.render_skill("zh")
