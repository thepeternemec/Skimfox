# Coco

Search repositories, read discussions and pull captions into a Python app or an AI agent. Coco gives 14 platforms a shared interface. Each action returns a list of items, the backend that answered and a record of what was tried.

[Quick start](#quick-start) · [Python API](#use-it-from-python) · [Add a channel](docs/development.md) · [Agent setup](docs/install.md) · [Troubleshooting](docs/troubleshooting.md)

Coco is an English-first fork of [Agent Reach](https://github.com/Panniantong/Agent-Reach). It keeps the `agent-reach` command, the `agent_reach` Python package and the version 1 JSON format.

## Quick start

Use Python 3.10 or newer. Install from this checkout. An unrelated project uses the same package name on PyPI.

```bash
git clone https://github.com/thepeternemec/Coco.git
cd Coco
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -c constraints.txt -e ".[dev]"
agent-reach channels --text
python examples/books.py
```

On Windows, create the environment with `py -3 -m venv .venv` and activate it with `.venv\Scripts\Activate.ps1` in PowerShell.

The example searches a tiny local library and prints **The Time Machine**. Once installed, both commands work offline without keys, a browser or `setup`. Edit [the example](examples/books.py) and run it again to try a new action.

## Make your first request

```bash
agent-reach github search --help
agent-reach github search "sqlite language:python" --limit 3 --backend github-api
agent-reach read https://github.com/thepeternemec/Coco --backend github-api
```

The last two commands call GitHub's public API. Public requests have rate limits. Omit `--backend` to let Coco choose a backend.

| To do this | Run |
| --- | --- |
| See the actions for one platform | `agent-reach channels youtube --text` |
| Inspect arguments, defaults and backends as JSON | `agent-reach channels youtube` |
| Prefer English captions | `agent-reach youtube subtitle jNQXAC9IVRw --lang en,en-orig` |
| Check local configuration offline | `agent-reach doctor --text` |
| Test a channel against the live service | `agent-reach check github --text` |

If the console script is outside your PATH, use `python -m agent_reach` with the same arguments.

## Use it from Python

```python
from agent_reach.api import read, run

result = run("github", "search", query="sqlite language:python", limit=3, backend="github-api")
if result["ok"]:
    for item in result["items"]:
        print(item["title"], item["url"])
else:
    print(result["error"]["code"], result["error"]["hint"])

repo = read("https://github.com/thepeternemec/Coco", backend="github-api")
if repo["items"]:
    print((repo["items"][0]["text"] or "")[:200])
```

Branch on `ok` and `error.code`. A successful search can return zero items. Fields such as `text` or `author` can be null. Check `meta.attempts` for fallback history. Public results marked `backend: "public-web"` can be excerpts.

The [developer guide](docs/development.md) explains the response format, local channels, testing and registration. The CLI and Python use the same dispatcher.

## Choose a channel

| Level | Channels | What you can request |
| --- | --- | --- |
| Default | `github`, `web`, `v2ex` | Repositories, issues, pull requests, pages, topics and replies |
| Default | `youtube`, `bilibili` | Video search, metadata and subtitles. YouTube also supports transcription |
| Optional | `reddit`, `xiaohongshu` | Posts, notes, discussions and available comments |
| Optional | `linkedin`, `boss` | Job listings and descriptions |
| Optional | `xueqiu`, `xiaoyuzhou` | Stock quotes and community posts, or podcast transcription |
| Experimental | `twitter`, `facebook`, `instagram` | Platform-specific search, profiles and posts. Availability can change |

`setup` prepares default channels. Add others as needed with `agent-reach add <channel>`. A channel can offer public results before setup. Access varies by action, account and service. See [capabilities and limits](agent_reach/skill/references/capabilities.md).

## Before enabling integrations

- **Local state.** Coco shares `~/.agent-reach/` with Agent Reach. Setup can install channel tools, migrate older installations and link instructions into detected agents' skill folders. See the [installation guide](docs/install.md) before running it.
- **Accounts.** Browser integrations can copy a site's session from a connected browser into a dedicated profile on first use. Review [session handling](agent_reach/skill/references/sessions.md) before using a signed-in channel. Only the user signs in.
- **External services.** Web search and reading can send queries and URLs to Exa or Jina. Transcription sends audio to Groq or OpenAI and can use paid quota. Keep private data out of public requests. Enter keys through the interactive configuration prompt.

## Contribute

Run `python -m pytest -q` for the offline suite. See [CONTRIBUTING.md](CONTRIBUTING.md) for all checks and the release process. Report vulnerabilities [privately](SECURITY.md).

Coco builds on the work of the Agent Reach contributors. [MIT license](LICENSE) · [Changelog](CHANGELOG.md)
