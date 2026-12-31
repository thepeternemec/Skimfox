# Skimfox

**Let your AI agent do the tab-hopping.**

Skimfox gives you a command-line tool and a Python API for 15 sources. Find European open datasets, search GitHub, read Reddit discussions and fetch YouTube captions. Queries return structured results with source links and a record of the backends used.

[Source code](https://github.com/thepeternemec/Skimfox) · [Developer guide](https://github.com/thepeternemec/Skimfox/blob/main/docs/development.md) · [Channel capabilities](https://github.com/thepeternemec/Skimfox/blob/main/skimfox/skill/references/capabilities.md)

## Install

Use Python 3.10 or newer in a virtual environment.

```bash
pip install skimfox
skimfox channels --text
```

The catalogue works offline. If your shell cannot find the command, use `python -m skimfox channels --text`.

## Search European data

This example looks up cycling datasets in France. It uses the public [European data portal](https://data.europa.eu/) and needs no API key or browser.

```bash
skimfox eu search "pistes cyclables Paris" --country fr --lang fr --limit 2
```

## Use Python

```python
from skimfox.api import run

result = run("github", "search", query="night trains Europe", limit=3, backend="github-api")
if result["ok"]:
    for item in result["items"]:
        print(item["title"], item["url"])
else:
    print(result["error"]["code"], result["error"]["hint"])
```

## Access and compatibility

Public services have rate limits. Some channels need extra tools or sign-in, and audio transcription can use paid quota. Read the [setup guide](https://github.com/thepeternemec/Skimfox/blob/main/docs/install.md) before enabling integrations or using a browser session.

Skimfox is an MIT-licensed fork of [Agent Reach](https://github.com/Panniantong/Agent-Reach). It provides the legacy `agent-reach` command and `agent_reach.api` imports and uses `~/.agent-reach/` for local state. Install it in a fresh environment if you already use Agent Reach.
