# Install or update Coco

Choose the installation that fits your work. Coco uses the same `agent-reach` command, package name and local state as Agent Reach. The similarly named PyPI project is unrelated. Always install from a Coco checkout.

## Develop in a virtual environment

Follow the [quick start](../README.md#quick-start) to install a local editable copy and the pinned development tools. An editable install picks up Python changes immediately. You can run the offline example, list channels and query public APIs without installing a skill or a dedicated browser.

## Install for an agent

Use [uv](https://docs.astral.sh/uv/getting-started/installation/) to install the command in its own tool environment. If another `agent-reach` is already installed, inspect `agent-reach version` and the [migration notes](#migrate-an-existing-installation) first. If you already have this checkout, start in its root and skip cloning.

```bash
git clone https://github.com/thepeternemec/Coco.git
cd Coco
uv tool install .
agent-reach version
agent-reach channels --text
```

If the command is missing, run `uv tool update-shell` and open a new terminal.

### Set up integrations

Run setup when you want to install the default channels' tools and register the agent instructions. Setup writes to `~/.agent-reach/`, places the skill in `~/.agents/skills/agent-reach/` and can create links or copies in detected agents' skill folders. It can migrate an older Agent Reach installation. Review the migration notes first if you already use it.

```bash
agent-reach setup --text
agent-reach doctor --text
```

For automation, omit `--text` and read the JSON. Inspect `result.default_channels` for individual failures even when the command completed. The generated setup summary is in `result.installation_report.markdown`. A successful installation does not verify live access.

The installed skill defaults to English on every system. Set `AGENT_REACH_LANG=zh` before setup to select the optional Chinese skill template. CLI messages and reference documents remain in English.

## Enable only what you use

```bash
agent-reach channels reddit --text
agent-reach add reddit
agent-reach check reddit --search --text
```

Adding a browser channel can install dependencies and prepare a dedicated browser. Before the first request, read [how sessions are reused](../agent_reach/skill/references/sessions.md). A connected local browser can supply that site's session. If a necessary action returns `NEED_LOGIN`, the user can run `agent-reach login reddit` and complete sign-in themselves.

Use the interactive prompt for credentials, for example `agent-reach configure groq-key`. Keep values out of chat and shell history.

## Update

- **Editable checkout.** From the checkout on the branch you follow, run `git pull --ff-only` and `python -m pip install -c constraints.txt -e ".[dev]"` in the activated environment. If you are developing a feature, integrate changes using your normal Git workflow.
- **uv tool from a checkout.** After updating the checkout, run `uv tool install --force .` to replace that tool. If you previously ran setup, `agent-reach update --sync-only` refreshes its tools and skill.
- **Published Coco release.** `agent-reach update --check` checks Coco on GitHub. If a newer release is available, `agent-reach update` can upgrade a uv installation and refresh enabled tools and instructions. If GitHub has no public release, use the checkout workflow above.

## Migrate an existing installation

Coco uses `~/.agent-reach/` and the `agent-reach` skill name. Switching between forks can replace the active command, linked instructions and shared settings. If you want to keep both environments independent, use a separate user account or container.

For a deliberate migration, back up your configuration privately, then run `uv tool install --force .` from the Coco checkout. Open a new terminal and confirm `agent-reach version` reports the uv installation. On migration from 1.5 or earlier, `agent-reach setup` preserves configuration, can remove older program copies and reports suggested channels. Review the installation report before enabling more channels.

## Remove

Preview the affected files with `agent-reach uninstall --dry-run`. Only after reviewing the list, use `agent-reach uninstall` to remove managed state and instructions. Remove the uv tool separately with `uv tool uninstall agent-reach`. For an editable installation, deactivate the virtual environment when finished.

[See troubleshooting](troubleshooting.md) for missing tools, logins, connection errors and recovery.
