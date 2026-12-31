# Coco

**European open data and the wider web, in one CLI and Python API.**

Find [cycle paths in Paris](https://data.europa.eu/data/datasets/https-opendata-paris-fr-explore-dataset-amenagements-cyclables-?locale=fr), read Vienna’s bicycle parking catalogue in German, or search GitHub for night train projects. Coco gives your AI agent the same JSON format across 15 channels, including Reddit and YouTube.

[Quick start](#quick-start) · [European data](#explore-european-data) · [Python API](#use-it-from-python) · [Add a channel](docs/development.md) · [Agent setup](docs/install.md) · [Troubleshooting](docs/troubleshooting.md)

Coco is an English-first fork of [Agent Reach](https://github.com/Panniantong/Agent-Reach). It keeps the `agent-reach` command, the `agent_reach` Python package and the version 1 JSON format.

## Quick start

Use Python 3.10 or newer. Install from this checkout. An unrelated project uses the same package name on PyPI. If you’re previewing a branch, select **Code → Download ZIP** on that branch, extract it and start inside the folder at the `python3` step.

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

## Explore European data

Search the [European data portal](https://data.europa.eu/) in French, then look up Vienna’s bicycle parking dataset in German. Both commands work without an account, API key or browser.

```bash
agent-reach eu search "pistes cyclables Paris" --country fr --lang fr --limit 3
agent-reach eu read 97ef14eb-f280-48a7-96c0-df03859b06c2 --lang de
```

- **Country** filters the catalogue by its two-letter country code. A catalogue can cover places beyond its borders.
- **Language** selects the title and description where available. English is the default. A dataset link can set the language with `?locale=de`. An explicit `--lang` takes precedence.
- **Source** links to the catalogue record. Each result includes available file formats and language details in `raw`. Coco reads metadata and leaves the dataset files on the publisher’s site.

## Search the wider web

Try a public GitHub search for open-source projects about European night trains. These requests use GitHub’s public API and are subject to rate limits.

```bash
agent-reach github search --help
agent-reach github search "night trains Europe" --limit 3 --backend github-api
agent-reach read https://github.com/thepeternemec/Coco --backend github-api
```

| To do this | Run |
| --- | --- |
| See the actions for one platform | `agent-reach channels youtube --text` |
| Inspect arguments, defaults and backends as JSON | `agent-reach channels youtube` |
| Prefer French captions, then English | `agent-reach youtube subtitle jNQXAC9IVRw --lang fr,en` |
| Check local configuration offline | `agent-reach doctor --text` |
| Test a channel against the live service | `agent-reach check github --text` |

If the console script is outside your PATH, use `python -m agent_reach` with the same arguments.

## Use it from Python

```python
from agent_reach.api import read, run

result = run("eu", "search", query="aménagements cyclables", country="fr", lang="fr", limit=3)
if result["ok"]:
    for item in result["items"]:
        print(item["title"], item["url"])
else:
    print(result["error"]["code"], result["error"]["hint"])

vienna = read("https://data.europa.eu/data/datasets/97ef14eb-f280-48a7-96c0-df03859b06c2?locale=de")
if vienna["items"]:
    print(vienna["items"][0]["raw"]["formats"])
```

Branch on `ok` and `error.code`. A successful search can return zero items. Fields such as `text` or `author` can be null. Check `meta.attempts` for fallback history. Public results marked `backend: "public-web"` can be excerpts.

The [developer guide](docs/development.md) explains the response format, local channels, testing and registration. The CLI and Python use the same dispatcher.

## Choose a channel

| Level | Channels | What you can request |
| --- | --- | --- |
| Default | `eu` | European dataset search, multilingual descriptions, publishers and file formats |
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
