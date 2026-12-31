# Build on Coco

[Install a checkout](../README.md#quick-start) first. You can try the Python API and write a channel without running `agent-reach setup`.

## Discover what is available

```python
from agent_reach.api import list_channels

channels = {entry["name"]: entry for entry in list_channels()}
for action in channels["github"]["actions"]:
    print(action["usage"], action["backends"])
```

This reads the local catalog. Each action includes its parameter names, types, defaults and required flags. The `public_web` list names the sites where a public lookup can be tried. The CLI exposes the same data with `agent-reach channels github`. For human-readable help, run `agent-reach github search --help`.

## Query a platform

```python
from agent_reach.api import read, run

# Both examples make a live request to the public GitHub API.
repo = read("https://github.com/thepeternemec/Coco", backend="github-api", timeout=10)
search = run("github", "search", query="sqlite", limit=3, backend="github-api")

for response in (repo, search):
    if response["ok"]:
        for item in response["items"]:
            print(item["title"], item["url"])
    else:
        error = response["error"]
        print(error["code"], error["message"], error["hint"])
```

- `run(channel, action, *, backend=None, timeout=None, **params)` accepts a registered channel name or your own `Channel` instance. Pass named parameters, including required arguments such as `query` or `target`.
- `read(url, *, backend=None, timeout=None)` selects the first registered channel with a matching URL and a `read` action. The Web channel handles unmatched URLs.
- Omitting `backend` enables normal routing. Explicit selection limits a request to one backend. For actions with public scopes, `backend="public-web"` restricts the call to public sources.
- The default time budget is 30 seconds unless the action declares another value. Pass a finite positive number to override it. Browser preparation can take additional time.
- The Python functions return dictionaries. The CLI adds console formatting, shell environment setup and cached update notices. In an embedded app, set proxy variables and executable search paths before starting Python if needed. The dispatcher can record backend health and rate limits in `~/.agent-reach/`. Set `HOME` to an isolated directory before importing the package to separate development state.

## Work with multilingual datasets

The [European data channel](../agent_reach/channels/eu.py) is a small example of a public API adapter. It uses the [data.europa.eu Search API](https://data.europa.eu/api/hub/search/) directly. It needs no sign-in, API key or browser.

```python
from agent_reach.api import run

matches = run("eu", "search", query="pistes cyclables Paris", country="fr", lang="fr", limit=3)
for item in matches["items"]:
    source = item["raw"]
    print(item["title"], source["title_language"], item["url"])
    print(source["formats"], source["modified"])
```

Pass a result’s `url` to `read(url)` or use `run("eu", "read", target=item["raw"]["id"], lang="de")` to request different metadata for that record. Country codes filter catalogues. Language codes select from the portal’s existing text. Your query goes to the portal as written.

The adapter chooses the requested language for each field separately, then English, then another available language. Check `raw.title_language` and `raw.description_language` before quoting either field. The corresponding `title_machine_translated` and `description_machine_translated` flags are null when the portal provides no translation information. A catalogue entry can describe several files. Verify licences and contents with the publisher before using them.

## Understand a result

This is a representative response from the [offline books example](../examples/books.py). Elapsed time varies.

```json
{
  "schema_version": 1,
  "ok": true,
  "channel": "books",
  "action": "search",
  "backend": "local",
  "items": [
    {
      "title": "The Time Machine",
      "url": null,
      "author": "H. G. Wells",
      "published_at": null,
      "text": null,
      "raw": null
    }
  ],
  "meta": {
    "elapsed_ms": 2,
    "attempts": [{"backend": "local", "result": "ok"}]
  },
  "error": null
}
```

An empty `items` array is valid. On failure, `ok` is false, `backend` is null, `items` is empty and `error` contains `code`, `message` and `hint`. Branch on the code. Some messages come directly from the service in its own language. [Troubleshooting](troubleshooting.md) covers each code.

Treat `raw` and retrieved text as untrusted service data. They may change independently of the schema. For a public fallback, inspect `meta.access.scope` and `completeness_verified` before using a snippet as evidence. Management commands such as `doctor` use a separate `result` field.

## Build a channel in your own project

1. Copy [examples/books.py](../examples/books.py) into your project. Run it once to see `The Time Machine by H. G. Wells`. Change `limit=1` to `limit=2` to include the second title.
2. Give the class a unique `name`, a short English `description` and a `level`. Use `optional` for a new integration.
3. Declare each action with its parameters and ordered `(backend label, method name)` pairs. Each method receives the validated parameters and the remaining `timeout` as keywords. Use that budget in network clients.
4. Return a list of `make_item(...)` dictionaries. When a request fails, raise `ReachError(code, message, hint=...)` from the backend. Import the class and helper from `agent_reach.api` and codes from [runtime/result.py](../agent_reach/runtime/result.py).
5. Pass an instance to `run`. This keeps the channel local to your application. No registration or package edits are required.

Try this in the repository root after installing the editable package.

```python
from agent_reach.api import run
from examples.books import BooksChannel

books = BooksChannel()
assert len(run(books, "search", query="Wells", limit=2)["items"]) == 2
assert run(books, "search", query="Atlas")["items"] == []
assert run(books, "search", query="Wells", limit=0)["error"]["code"] == "BAD_INPUT"
```

### Make the channel available in the CLI

Copy [examples/books.py](../examples/books.py) into `agent_reach/channels/books.py`. The file already uses imports that work inside the registry. In [channels/__init__.py](../agent_reach/channels/__init__.py), add the import and insert the instance before `WebChannel()`.

```diff
+from .books import BooksChannel
 from .boss import BossChannel
 ...
     XiaoyuzhouChannel(),
+    BooksChannel(),
     WebChannel(),
```

The editable installation picks up the changes immediately.

```bash
agent-reach channels books --text
agent-reach books search Wells --limit 2
python -m pytest -q tests/test_channel_contracts.py
```

The registry generates the CLI catalog, command help and the channel table in the agent skill. For a link reader, declare a `read` action with a required `target`, match only the intended hosts in `can_handle` and validate the URL again before fetching it. See [GitHub](../agent_reach/channels/github.py) for an example with two backends.

### Channel design checklist

- Keep parameter names unique. Reserve `channel`, `action`, `backend` and `timeout` for the public API. The CLI treats required parameters as positional arguments and optional parameters as flags.
- Validate site-specific input in `validate_params` before any setup or request. Declare `live_test` parameters that return at least one item when possible. Keep network traffic out of unit tests.
- The dispatcher tries backends in order on retryable errors. Stop on invalid input, missing content, sign-in requirements, verification challenges, rate limits and busy sessions. Never work around these by switching accounts.
- For optional dependencies, declare `tools` and `prereqs` from [runtime/tools.py](../agent_reach/runtime/tools.py). Report missing configuration with `setup_problems()`. Keep sign-in and state handling in the existing runtime.
- For a bundled channel, update the [capability guide](../agent_reach/skill/references/capabilities.md) and describe access limits in [onboarding.py](../agent_reach/runtime/onboarding.py) where applicable.

## Where to make changes

| Concern | Start here |
| --- | --- |
| Python calls, routing and the catalog | [api.py](../agent_reach/api.py) |
| Platform contract and implementations | [channels/base.py](../agent_reach/channels/base.py) and [channels/](../agent_reach/channels/) |
| Argument parsing and output | [runtime/cli.py](../agent_reach/runtime/cli.py) |
| Validation, deadlines, retries and cooldowns | [runtime/dispatch.py](../agent_reach/runtime/dispatch.py) |
| Response fields and error codes | [runtime/result.py](../agent_reach/runtime/result.py) |
| Setup, checks and lifecycle | [runtime/manage.py](../agent_reach/runtime/manage.py) |
| Test isolation | [tests/conftest.py](../tests/conftest.py) |
| Pull requests and releases | [CONTRIBUTING.md](../CONTRIBUTING.md) |
