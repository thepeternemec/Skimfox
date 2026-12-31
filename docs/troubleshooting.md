# Troubleshooting

Start with `agent-reach version` and `agent-reach doctor --text`. Both work offline. For a live test, run `agent-reach check github --text` or replace `github` with the affected channel. Add `--search` to test search or job listings only.

## Common setup problems

| Symptom | Next step |
| --- | --- |
| The shell cannot find `agent-reach` | Activate the virtual environment and try `python -m agent_reach version`. For uv tool installs, run `uv tool update-shell` and reopen the terminal. |
| An example imports a different version | Inspect `python -c "import agent_reach as ar; print(ar.__file__)"`. Install from the [Coco checkout](../README.md#quick-start) in the intended environment. |
| The channel is missing an argument | Use `agent-reach channels github --text` and `agent-reach github search --help` to inspect the command. Use `--` before a literal query starting with a dash. |
| A tool is missing | Use `agent-reach add <channel>` to install that channel's tools. Inspect installed versions with `agent-reach doctor`. |
| The shell reports a pattern error for `.[dev]` | Keep the quotes in `python -m pip install -c constraints.txt -e ".[dev]"`. |

## Query errors

When `ok` is false, read `error.code`, `error.message` and `error.hint`. Check `meta.attempts` for the backend history.

| Code | What to do |
| --- | --- |
| `BAD_INPUT` | Inspect the action help for required arguments, allowed backends and defaults. |
| `NOT_FOUND` | Check the URL, ID, username or requested subtitle languages. |
| `NEED_SETUP` | Check for missing tools, keys or browser connections. Use the private prompt to supply configuration. |
| `NEED_LOGIN` | The selected action needs a valid session. If the task requires it, the user signs in with `agent-reach login <channel>`. |
| `PLATFORM_BLOCKED` | Stop automated requests. The user must resolve verification on the official site. |
| `RATE_LIMITED` | Wait for the reported cooldown. Do not switch accounts or backends to keep querying. |
| `BUSY` | Let the current browser session or queued work finish. Leave sign-in windows open. |
| `TIMEOUT` | Identify the failing step. If the service is slow, consider a larger `--timeout` budget. |
| `UPSTREAM_BROKEN` | Inspect the upstream message and tool version. Check for an available update if the error concerns an outdated dependency. Avoid retry loops. |

## Read the local status

| Status | Meaning |
| --- | --- |
| `not_added` | Enable the channel with `agent-reach add <channel>` when needed. |
| `needs_setup` | Review the channel's `problems` field. |
| `needs_login` | The tested action required sign-in. |
| `needs_user_action` | The platform requested manual verification. |
| `unverified` | No current successful live check is available. |
| `search_ready` | A search passed. Check other actions separately. |
| `ready` | Inspect `verified_actions` to see which actions passed within the last 24 hours. |
| `cooldown` | A rate limit remains active. |
| `broken` | The last check failed for another reason. Inspect its error. |

A channel with `regressed: true` has an action that passed previously and failed on the latest check.

## Browser and sign-in

Check `agent-reach browser status`. Use `agent-reach browser setup` to prepare the dedicated browser. An incompatible user-owned bridge is left intact. After fixing a download problem, use `agent-reach browser setup --retry-cloak`.

If another application uses port 9222, leave it running. Pick a free port, for example `agent-reach configure browser-port 9333`. The dedicated browser will use the new port on its next launch.

A connected Chrome profile can supply a site-specific session on first use. Check [session handling](../agent_reach/skill/references/sessions.md) before importing, signing out or removing a channel. Removal also clears the managed site login and prunes unused private tools.

## Proxies, skills and updates

- `agent-reach configure proxy` prompts privately. The CLI respects an existing `HTTPS_PROXY` first. For noninteractive configuration, use `--stdin` and a trusted secret source.
- `agent-reach skill` lists installed instructions. Use `agent-reach skill link <skills-dir>` for another agent. Use `skill unlink <skills-dir>` to opt out of future automatic placement. Systems without symlink support receive a copy.
- Follow the [update guide](install.md#update) for your installation. To roll back a uv tool to a known good checkout, run `uv tool install --force .` there and then `agent-reach update --sync-only` if you previously enabled integrations.

If you still need help, include sanitized steps and diagnostics using the [contribution guide](../CONTRIBUTING.md#open-a-pull-request). Report security issues [privately](../SECURITY.md).
