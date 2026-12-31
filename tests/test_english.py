"""User-facing output is English even when the host locale is not."""

import json
import re
import subprocess
from pathlib import Path

import pytest

from agent_reach.channels import get_all_channels, youtube
from agent_reach.runtime import cli, manage, onboarding

HAN = re.compile(r"[\u3400-\u9fff]")


def test_cli_catalog_and_setup_are_english(capsys):
    assert cli.main(["channels"]) == 0
    catalog = json.loads(capsys.readouterr().out)
    assert not HAN.search(json.dumps(catalog["channels"], ensure_ascii=False))
    channels = get_all_channels()
    summary = onboarding.capability_summary(channels, [])
    assert not HAN.search(json.dumps(summary, ensure_ascii=False))
    report = onboarding.installation_report({
        "version": "test",
        "capability_summary": summary,
        "migration": {"suggested_channels": ["bilibili"]},
        "default_channels": [{"channel": "web", "ok": True}],
    })
    assert "Bilibili" in report and "1.5" in report
    assert not HAN.search(report)


def test_installed_instructions_default_to_english(monkeypatch):
    monkeypatch.delenv("AGENT_REACH_LANG", raising=False)
    for var in ("LANG", "LC_ALL", "LC_MESSAGES"):
        monkeypatch.setenv(var, "zh_CN.UTF-8")
    monkeypatch.setattr(manage, "linked_agents", lambda: {})
    manage.place_skill()
    for path in manage.skill_dir().rglob("*.md"):
        assert not HAN.search(path.read_text(encoding="utf-8")), path.name
    monkeypatch.setenv("AGENT_REACH_LANG", "zh")
    assert HAN.search(manage.render_skill())


@pytest.mark.parametrize("language,expected", [(None, "en"), ("zh,en", "zh")])
def test_caption_preference_is_english_unless_overridden(monkeypatch, capsys, language, expected):
    def two_tracks(args, timeout, cwd):
        for code in ("zh", "en"):
            (Path(cwd) / f"clip.{code}.vtt").write_text(
                f"WEBVTT\n\n00:00:00.000 --> 00:00:01.000\n{code}\n", encoding="utf-8"
            )
        return "Two tracks"

    monkeypatch.setattr(youtube, "_run_ytdlp", two_tracks)
    args = ["youtube", "subtitle", "jNQXAC9IVRw"]
    if language:
        args += ["--lang", language]
    assert cli.main(args) == 0
    assert json.loads(capsys.readouterr().out)["items"][0]["raw"]["lang"] == expected


def test_podcast_script_explains_usage_in_english(bash_executable):
    script = Path(__file__).resolve().parents[1] / "agent_reach/scripts/transcribe_xiaoyuzhou.sh"
    result = subprocess.run([bash_executable, script.as_posix(), "--help"], check=True, capture_output=True)
    assert b"Usage" in result.stdout and b"--polish" in result.stdout
