# Install or update Skimfox

Use Python 3.10 or newer in a fresh virtual environment. Install directly from the [latest GitHub release](https://github.com/thepeternemec/Skimfox/releases/latest). No GitHub account, package registry login or API key is needed.

```bash
pip install https://github.com/thepeternemec/Skimfox/releases/latest/download/skimfox.zip
skimfox version
skimfox channels --text
```

This installs both the CLI and the Python API. If your shell cannot find the command, use `python -m skimfox channels --text`.

To pin the first release, install the published wheel directly.

```bash
pip install https://github.com/thepeternemec/Skimfox/releases/download/v1.7.0/skimfox-1.7.0-py3-none-any.whl
```

Keep the URL in the install command. It selects the official Skimfox release. Pip downloads the dependencies from your configured Python package index.

## Try a public search

Search the [European data portal](https://data.europa.eu/) directly, without running setup or connecting a browser.

```bash
skimfox eu search "pistes cyclables Paris" --country fr --lang fr --limit 2
```

If you only need public datasets, you can stop here. Some other actions use third-party tools, site accounts or paid transcription services. See [channel capabilities](../skimfox/skill/references/capabilities.md) before enabling them.

## Develop in a virtual environment

Follow the [quick start](../README.md#development-install) to install a local editable copy and the pinned development tools. An editable install picks up Python changes immediately. You can run the offline example, list channels and query public APIs without installing a skill or a dedicated browser.

## Install for an agent

Use [uv](https://docs.astral.sh/uv/getting-started/installation/) to install the command in its own tool environment. If `agent-reach` or `skimfox` is already installed, inspect its version and read the [migration notes](#migrate-an-existing-installation) first. The public ZIP works without a local checkout.

```bash
uv tool install https://github.com/thepeternemec/Skimfox/releases/latest/download/skimfox.zip
skimfox version
skimfox channels --text
```

If the command is missing, run `uv tool update-shell` and open a new terminal. To work from a checkout instead, run `uv tool install .` in the repository root.

### Set up integrations

Run setup when you want to install the default channels' tools and register the agent instructions. Setup writes to `~/.agent-reach/`, places the skill in `~/.agents/skills/skimfox/` and can create links or copies in detected agents' skill folders. It can migrate an older Agent Reach installation. Review the migration notes first if you already use it.

```bash
skimfox setup --text
skimfox doctor --text
```

For automation, omit `--text` and read the JSON. Inspect `result.default_channels` for individual failures even when the command completed. The generated setup summary is in `result.installation_report.markdown`. A successful installation does not verify live access.

The installed skill defaults to English on every system. Set `SKIMFOX_LANG=zh` before setup to select the optional Chinese skill template. CLI messages and reference documents remain in English.

## Enable only what you use

```bash
skimfox channels reddit --text
skimfox add reddit
skimfox check reddit --search --text
```

Adding a browser channel can install dependencies and prepare a dedicated browser. Before the first request, read [how sessions are reused](../skimfox/skill/references/sessions.md). A connected local browser can supply that site's session. If a necessary action returns `NEED_LOGIN`, the user can run `skimfox login reddit` and complete sign-in themselves.

Use the interactive prompt for credentials, for example `skimfox configure groq-key`. Keep values out of chat and shell history.

## Update

- **GitHub release.** Run `python -m pip install --upgrade https://github.com/thepeternemec/Skimfox/releases/latest/download/skimfox.zip` in the same environment.
- **Editable checkout.** From the checkout on the branch you follow, run `git pull --ff-only` and `python -m pip install -c constraints.txt -e ".[dev]"` in the activated environment. If you are developing a feature, integrate changes using your normal Git workflow.
- **uv tool from a checkout.** After updating the checkout, run `uv tool install --force .` to replace that tool. If you previously ran setup, `skimfox update --sync-only` refreshes its tools and skill.
- **uv tool from a GitHub release.** Use `skimfox update --check` to check GitHub for a newer release. Run `skimfox update` to upgrade the tool and refresh its enabled integrations.

## Migrate an existing installation

Skimfox ships the `agent-reach` command and `agent_reach.api` imports for compatibility. New scripts should use `skimfox` and `skimfox.api`. Skimfox continues to read the existing configuration, sessions and managed tools in `~/.agent-reach/`. Keep that directory in place.

- **Existing Python project.** Install Skimfox in a fresh virtual environment. The two distributions provide some of the same files, so installing both into one Python environment can break the compatibility commands.
- **Existing agent skill.** Setup writes the `skimfox` skill separately and leaves any `agent-reach` skill in place. Select Skimfox in your agent if both appear. `SKIMFOX_LANG` takes precedence over the older `AGENT_REACH_LANG` setting.
- **Existing uv tool.** Check `uv tool list` first. The compatibility command can conflict with the old launcher. Use `--force` only when you intend to switch the active command. Avoid switching between installations that share state.

For a deliberate migration, back up your configuration privately, then run `uv tool install --force .` from the Skimfox checkout. Open a new terminal and confirm `skimfox version` reports the uv installation. On migration from 1.5 or earlier, `skimfox setup` preserves configuration, can remove older program copies and reports suggested channels. Review the installation report before enabling more channels.

## Remove

Preview the affected files with `skimfox uninstall --dry-run`. Only after reviewing the list, use `skimfox uninstall` to remove managed state and instructions. Remove the uv tool separately with `uv tool uninstall skimfox`. For an editable installation, deactivate the virtual environment when finished.

[See troubleshooting](troubleshooting.md) for missing tools, logins, connection errors and recovery.
