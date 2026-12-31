"""Release notes and publishing should describe the same tested package."""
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


def test_pypi_metadata_and_instructions_match_the_cli():
    from importlib.metadata import distribution

    package = distribution("skimfox")
    assert package.version == __version__
    assert package.metadata["Description-Content-Type"].startswith("text/markdown")
    description = (ROOT / "PYPI.md").read_text(encoding="utf-8").strip()
    assert package.metadata["Description"].strip() == description
    assert "pip install skimfox" in description
    assert any(e.name == "skimfox" and e.group == "console_scripts" for e in package.entry_points)


def test_pypi_only_receives_tested_python_distributions():
    workflow = yaml.safe_load((ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8"))
    jobs = workflow["jobs"]
    upload = next(s["with"] for s in jobs["build"]["steps"]
                  if s.get("uses", "").startswith("actions/upload-artifact@"))
    assert set(upload["path"].splitlines()) == {"dist/*.whl", "dist/*.tar.gz"}
    assert jobs["release"]["needs"] == "build"
    publish = jobs["pypi"]
    assert publish["needs"] == "release"
    assert publish["environment"] == "pypi"
    assert publish["permissions"] == {"id-token": "write"}
    assert publish["steps"][0]["with"]["name"] == upload["name"]
    assert publish["steps"][-1]["uses"].startswith("pypa/gh-action-pypi-publish@")
    assert not any("run" in step for step in publish["steps"])
