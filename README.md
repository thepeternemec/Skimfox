<p align="center">
  <img src="docs/assets/skimfox.png" width="146" height="146" alt="The Skimfox mascot, a red fox with an S-shaped tail">
</p>

<h1 align="center">Skimfox</h1>
<p align="center"><strong>Let your AI agent do the tab-hopping.</strong></p>
<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#explore-european-data">European data</a> ·
  <a href="#use-it-from-python">Python API</a> ·
  <a href="docs/development.md">Build a channel</a> ·
  <a href="docs/install.md">Agent setup</a>
</p>

Skimfox gives AI agents a CLI and Python API for **15 sources**. Search GitHub, read Reddit discussions, fetch YouTube captions or explore European open data. Every request returns the same JSON structure, including source links and a record of which backends responded.

## Quick start

Use Python 3.10 or newer in a fresh virtual environment. Install the CLI and Python API directly from the [latest GitHub release](https://github.com/thepeternemec/Skimfox/releases/latest). No account or API key is needed for this example.

```bash
pip install https://github.com/thepeternemec/Skimfox/releases/latest/download/skimfox.zip
skimfox channels --text
skimfox eu search "pistes cyclables Paris" --country fr --lang fr --limit 2
```

The channel list works offline. The search queries the European data portal for datasets like the [Paris cycle network](https://data.europa.eu/data/datasets/https-opendata-paris-fr-explore-dataset-amenagements-cyclables-?locale=fr). You can run both commands without `skimfox setup`.

For an isolated command-line tool, a pinned version or help upgrading, see the [installation guide](docs/install.md).

### Development install

Clone the repository to run the examples, edit the code or build your own channel.

```bash
git clone https://github.com/thepeternemec/Skimfox.git
cd Skimfox
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -c constraints.txt -e ".[dev]"
skimfox channels --text
python examples/books.py
```

On Windows, create the environment with `py -3 -m venv .venv` and activate it with `.venv\Scripts\Activate.ps1` in PowerShell.

The last two commands run offline. The [books example](examples/books.py) searches a local library and prints `The Time Machine by H. G. Wells`. Change the query to try your own search without running `setup`.

Upgrading from Agent Reach? Existing `agent-reach` commands and `agent_reach.api` imports still work. Read the [migration notes](docs/install.md#migrate-an-existing-installation) before installing over a previous copy.

## Explore European data

Use a dataset ID or link from a [European data portal](https://data.europa.eu/) search to inspect a record. For example, read Vienna’s bicycle parking catalogue in German.

```bash
skimfox eu read 97ef14eb-f280-48a7-96c0-df03859b06c2 --lang de
```

- **Country** filters the catalogue by its two-letter country code. A catalogue can cover places beyond its borders.
- **Language** selects the title and description where available. English is the default. A dataset link can set the language with `?locale=de`. An explicit `--lang` takes precedence.
- **Source** links to the catalogue record. Each result includes available file formats and language details in `raw`. Skimfox reads metadata and leaves the dataset files on the publisher’s site.

## Search the wider web

Try a public GitHub search for open-source projects about European night trains. These requests use GitHub’s public API and are subject to rate limits.

```bash
skimfox github search --help
skimfox github search "night trains Europe" --limit 3 --backend github-api
skimfox read https://github.com/thepeternemec/Skimfox --backend github-api
```

| To do this | Run |
| --- | --- |
| See the actions for one platform | `skimfox channels youtube --text` |
| Inspect arguments, defaults and backends as JSON | `skimfox channels youtube` |
| Prefer French captions, then English | `skimfox youtube subtitle jNQXAC9IVRw --lang fr,en` |
| Check local configuration offline | `skimfox doctor --text` |
| Test a channel against the live service | `skimfox check github --text` |

If the console script is outside your PATH, use `python -m skimfox` with the same arguments.

## Use it from Python

```python
from skimfox.api import read, run

result = run("eu", "search", query="pistes cyclables Paris", country="fr", lang="fr", limit=2)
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

`setup` prepares default channels. Add others as needed with `skimfox add <channel>`. A channel can offer public results before setup. Access varies by action, account and service. See [capabilities and limits](skimfox/skill/references/capabilities.md).

## Before enabling integrations

- **Local state.** Skimfox shares `~/.agent-reach/` with Agent Reach. Setup can install channel tools, migrate older installations and link instructions into detected agents' skill folders. See the [installation guide](docs/install.md) before running it.
- **Accounts.** Browser integrations can copy a site's session from a connected browser into a dedicated profile on first use. Review [session handling](skimfox/skill/references/sessions.md) before using a signed-in channel. Only the user signs in.
- **External services.** Web search and reading can send queries and URLs to Exa or Jina. Transcription sends audio to Groq or OpenAI and can use paid quota. Keep private data out of public requests. Enter keys through the interactive configuration prompt.

## Contribute

Run `python -m pytest -q` for the offline suite. See [CONTRIBUTING.md](CONTRIBUTING.md) for all checks and the release process. Report vulnerabilities [privately](SECURITY.md).

Skimfox is an English-first fork of [Agent Reach](https://github.com/Panniantong/Agent-Reach). We thank the original contributors and preserve the version 1 JSON format.

[MIT licence](LICENSE) · [Changelog](CHANGELOG.md) · [Troubleshooting](docs/troubleshooting.md)
