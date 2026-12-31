"""Release notes and publishing should describe the same tested package."""
import json
from pathlib import Path

import yaml

from scripts.release_notes import release_notes
from skimfox import __version__

ROOT = Path(__file__).resolve().parents[1]


def test_release_notes_use_the_tag_and_exclude_upstream_history():
    changelog = """## [Unreleased]

## [2.4.0] - 2026-01-01

Try [install](docs/install.md#quick-start) or [sample](examples/test.py).

### Details
[External](https://example.org/)

## Upstream history
Old notes
"""
    notes = release_notes(changelog, "v2.4.0", "owner/project")
    assert "(https://github.com/owner/project/blob/v2.4.0/docs/install.md#quick-start)" in notes
    assert "(https://github.com/owner/project/blob/v2.4.0/examples/test.py)" in notes
    assert "[External](https://example.org/)" in notes
    assert "### Details" in notes
    assert "Old notes" not in notes


def test_install_shortcut_goes_directly_to_the_official_github_release():
    config = json.loads((ROOT / "infra/install/vercel.json").read_text(encoding="utf-8"))
    target = "https://github.com/thepeternemec/Skimfox/releases/latest/download/skimfox.zip"
    assert config["redirects"] == [
        {"source": path, "destination": target, "permanent": False}
        for path in ("/", "/skimfox.zip")
    ]


def test_package_metadata_and_instructions_match_the_cli():
    from importlib.metadata import distribution

    package = distribution("skimfox")
    assert package.version == __version__
    assert package.metadata["Description-Content-Type"].startswith("text/markdown")
    description = (ROOT / "README.md").read_text(encoding="utf-8").strip()
    assert package.metadata["Description"].strip() == description
    install = "pip install https://skimfox.vercel.app"
    assert install in description
    guide = (ROOT / "docs/install.md").read_text(encoding="utf-8")
    assert install in guide and install in (ROOT / "llms.txt").read_text(encoding="utf-8")
    assert "uv tool install https://skimfox.vercel.app/skimfox.zip" in guide
    assert "pip install https://github.com/thepeternemec/Skimfox/releases/latest/download/skimfox.zip" in guide
    assert any(e.name == "skimfox" and e.group == "console_scripts" for e in package.entry_points)


def test_only_tag_pushes_publish_and_the_public_install_needs_no_credentials():
    workflow = yaml.safe_load((ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8"))
    # PyYAML reads an unquoted "on" as True under YAML 1.1.
    triggers = workflow.get("on", workflow.get(True))
    assert triggers["push"] == {"tags": ["v*"]}
    assert "workflow_dispatch" in triggers
    jobs = workflow["jobs"]
    assert set(jobs) == {"build", "release", "verify"}
    assert workflow["permissions"] == {}
    assert jobs["build"]["if"] == "github.event_name == 'push'"
    assert jobs["build"]["permissions"] == {"contents": "read"}
    assert jobs["release"]["needs"] == "build"
    assert jobs["release"]["permissions"] == {"contents": "write"}
    assert jobs["verify"]["needs"] == "release"
    assert jobs["verify"].get("permissions", {}) == {}
    assert "secrets." not in str(jobs["verify"])
    verify = jobs["verify"]["steps"][-1]["run"]
    assert "releases/latest/download/skimfox.zip" in verify
    assert "https://skimfox.vercel.app" in verify
    assert "thepeternemec/Skimfox" in verify


def test_release_job_publishes_the_same_files_as_the_build():
    jobs = yaml.safe_load((ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8"))["jobs"]
    upload = next(s["with"] for s in jobs["build"]["steps"]
                  if s.get("uses", "").startswith("actions/upload-artifact@"))
    assert set(upload["path"].splitlines()) == {
        "dist/*.whl", "dist/*.tar.gz", "dist/skimfox.zip", "dist/notes.md"
    }
    download = jobs["release"]["steps"][0]["with"]
    assert download == {"name": upload["name"], "path": "dist"}
    command = jobs["release"]["steps"][-1]["run"]
    assert "gh release create" in command
    assert "--verify-tag" in command
    assert "dist/*.whl dist/*.tar.gz dist/skimfox.zip" in command
    assert "--notes-file dist/notes.md" in command
