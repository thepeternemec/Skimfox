# Contributing to Skimfox

Start with the [editable install](README.md#development-install). Run `python examples/books.py` to confirm your environment before working on an adapter. No live accounts or service keys are needed for development.

## Local checks

With the virtual environment active, run these from the repository root.

```bash
python -m ruff check skimfox agent_reach examples scripts tests
python -m mypy skimfox agent_reach examples
python -m pytest -q
```

For a quick iteration, run `python -m pytest -q tests/test_developer_api.py tests/test_channel_contracts.py` or select one file. On systems with Bash, `./test.sh` creates a temporary home and environment, downloads dependencies and exercises the installed CLI and tests. CI also builds a wheel and runs it outside the checkout.

Use `constraints.txt` with the development install. When changing a dependency, update the tested pin, check the supported Python versions and record the reason in your pull request.

## Add or fix a channel

Follow the [developer guide](docs/development.md#build-a-channel-in-your-own-project). Start with a failing offline test using a small, sanitized service response. Keep channel-specific parsing in the adapter and share validation, deadlines, public fallback and result handling through the dispatcher.

- Keep platform operations read-only. Never sign in on the user's behalf, read a personal browser's cookie database or expose credentials.
- Declare third-party tools and prerequisites in the existing runtime. Keep managed files under the established state directory and record ownership before cleanup.
- Update the catalog help, capability notes and setup guidance when an action or access requirement changes. Keep user-facing text in English and preserve source content in its original language.
- Exercise both good input and failure paths. Include empty results, invalid input and a representative service error when applicable.

For a new or changed platform integration, verify it on an authorized account or public source before merging. Add the channel if needed, then run `skimfox check <channel> --text`. For browser channels, review [session reuse](skimfox/skill/references/sessions.md) before testing. Report any actions you could not verify. Do not retry a rate limit or verification challenge through another account.

## Open a pull request

Target the `main` branch of `thepeternemec/Skimfox`. Describe the behavior change and include the checks you ran. For a live check, share only sanitized results. Keep credentials, cookies, personal paths and raw account data out of commits, logs and screenshots.

Use [private reporting](SECURITY.md) for vulnerabilities. For other bugs, include the OS, Python version, `skimfox version`, steps to reproduce, expected result and the error code. Remove personal data before attaching diagnostics.

## Release checklist for maintainers

1. Set matching versions in `pyproject.toml` and `skimfox/__init__.py`. Start the dated section in [CHANGELOG.md](CHANGELOG.md) with a short English summary of what changed and any action users need to take.
2. Run the offline checks above. Then, on the release candidate with the required accounts and keys, run `python scripts/record_release_acceptance.py`. Use `--only <channel>` to repeat specific channels and `--episode <url>` to supply a podcast episode. Live checks can use provider quota.
3. Review the evidence and any explicitly approved waivers. Run `python scripts/check_release_acceptance.py`. Commit the updated `.github/release-acceptance.json` only for that tested source. Evidence expires after seven days. Changes to package code or dependency metadata require fresh evidence.
4. For the first upload, register a [pending PyPI publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) for project `skimfox`, GitHub owner `thepeternemec`, repository `Skimfox`, workflow `release.yml` and environment `pypi`. Restrict the GitHub environment to release tags. Subsequent releases reuse the publisher.
5. After review and merge, tag the tested commit with `vX.Y.Z` and push that tag. The [release workflow](.github/workflows/release.yml) checks the version, tests and acceptance record. It installs the wheel, source distribution and GitHub ZIP in separate environments. It publishes all three to GitHub and sends the same wheel and source distribution to PyPI using Trusted Publishing.
6. Confirm the distributions on both services have matching SHA-256 digests. In a clean environment outside the checkout, run `pip install skimfox`, `skimfox version` and `skimfox channels --text`. If PyPI authentication fails after GitHub publication, correct the publisher settings and rerun only the failed job on the original workflow run.
