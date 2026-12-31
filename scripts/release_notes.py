"""Render a single changelog entry with links that work on GitHub Releases."""
import os
import re
from pathlib import Path


def release_notes(changelog: str, tag: str, repository: str) -> str:
    version = tag.removeprefix("v")
    match = re.search(
        rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## |\Z)",
        changelog,
        re.MULTILINE | re.DOTALL,
    )
    if not match or not match[1].strip():
        raise ValueError(f"CHANGELOG.md has no release notes for {version}")
    base = f"https://github.com/{repository}/blob/{tag}/"
    return re.sub(r"\]\((?=(?:docs|examples|\.github)/)", f"]({base}", match[1].strip())


if __name__ == "__main__":
    print(release_notes(
        Path("CHANGELOG.md").read_text(encoding="utf-8"),
        os.environ["GITHUB_REF_NAME"],
        os.environ["GITHUB_REPOSITORY"],
    ))
