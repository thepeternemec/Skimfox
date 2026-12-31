# Changelog

## [Unreleased]

- Use `pip install https://skimfox.vercel.app` for the latest GitHub release. For uv, use `uv tool install https://skimfox.vercel.app/skimfox.zip`. The release workflow verifies the public ZIP in a clean environment without credentials. Maintainers can repeat the check without publishing a new version.

## [1.7.0] - 2026-12-31

This is the first Skimfox release. The version continues from Agent Reach 1.6.2. It includes 15 channels and 42 actions with a shared JSON format. Install the latest Skimfox release in a fresh Python 3.10+ environment. No account is needed.

```bash
pip install https://skimfox.vercel.app
skimfox channels --text
skimfox eu search "pistes cyclables Paris" --country fr --lang fr --limit 2
```

To pin this version, install the [Skimfox 1.7.0 wheel](https://github.com/thepeternemec/Skimfox/releases/download/v1.7.0/skimfox-1.7.0-py3-none-any.whl).

### Highlights

- Skimfox is the new repository, CLI, Python package and agent skill name. The `agent-reach` launcher, `agent_reach.api` imports and existing `~/.agent-reach/` settings remain compatible. See the [migration notes](docs/install.md#migrate-an-existing-installation).
- Search the European data portal with `eu search` and inspect a dataset with `eu read`. Filter by catalogue country, choose a preferred language and see where the portal flags machine translation.
- Skimfox now opens in English. Channel descriptions, setup reports, errors and agent references use English. The Chinese agent template remains available with `SKIMFOX_LANG=zh`.
- Explore a single channel with `skimfox channels github --text` and inspect arguments with `skimfox github search --help`.
- Import `list_channels`, `run` and `read` from `skimfox.api`. You can pass your own channel instance to `run`. Try [the offline example](examples/books.py).
- YouTube captions prefer English by default. Override the order with `--lang`. The dedicated CloakBrowser profile uses British English (`en-GB`).
- Updates now follow Skimfox releases. A successful local example no longer creates an installation record.

### Live verification and known limits

18 of 42 actions passed live checks, including European data, GitHub, web search and reading, V2EX, public video metadata and YouTube captions. The maintainer approved the following 24 exceptions for this version. These actions remain available, but we could not verify them live.

| Reason | Actions |
| --- | --- |
| The public web service rate-limited the checks | `twitter search`, `reddit search`, `reddit read`, `facebook search`, `xiaohongshu search`, `xiaohongshu read`, `linkedin jobs`, `linkedin read`, `boss search` |
| The job search returned no link to test | `boss read` |
| A site tool or signed-in session was unavailable | `twitter profile`, `twitter tweets`, `twitter thread`, `reddit subreddit`, `facebook profile`, `instagram search`, `instagram profile`, `instagram posts`, `bilibili subtitle`, `xiaohongshu comments`, `xueqiu hot_posts`, `xueqiu hot_stocks` |
| Transcription needs a provider key and may incur charges | `youtube transcribe`, `xiaoyuzhou transcribe` |

See the [verification record](.github/release-acceptance.json) for the backend and outcome of each check. Run `skimfox check <channel> --text` to test a channel in your environment.

## Upstream history

The following entries describe [Agent Reach](https://github.com/Panniantong/Agent-Reach) before this fork. Issue and pull request numbers in these entries refer to that project. Historical installation instructions may no longer apply.

## [1.6.2] - 2026-12-12

- Several security issues are fixed: Bilibili opens only real Bilibili short links, so a crafted link can no longer make it open files on your computer or addresses on your local network; Bilibili login uses only Agent Reach's own saved login and never reads the logins in your own browser. Thanks to a security researcher who reported these privately.
- Since November, fresh installs of the dedicated browser failed and fell back to the Chrome on your computer. This is fixed; if yours didn't install, ask your AI to set up the dedicated browser again.
- Fixed: a Bilibili QR login that saved nothing, LinkedIn jobs on Chinese pages, Beijing exchange stocks on Xueqiu, missing YouTube subtitle text, and occasional V2EX timeouts.
- On Windows, no more black console windows popping up, and output no longer gets garbled on Chinese Windows.

### Technical changes

- Security (#1024): Bilibili resolves `b23.tv` short links only when they are http(s) and the host is exactly `b23.tv`; `file://`, loopback and intranet targets are refused. bili-cli runs with browser-cookie3 blocked, so it uses only the login saved under `~/.agent-reach/` (on Windows it could previously read the user's own browser cookies). The dedicated browser connection follows only our own loopback debugging port.
- Dedicated browser: CloakBrowser installs with `playwright<1.65` (cloakbrowser 0.6.3 imports an API removed in 1.65); broken installs are repaired by `agent-reach browser setup --retry-cloak` (#1024). Install timeouts keep their diagnostics (#899).
- Bilibili: when the upstream QR login saves an empty credential, the Bilibili login is reused from a connected browser session; if that is not possible, the hint names upstream bili-cli#32 (#914).
- LinkedIn, Instagram: OpenCLI 2.0.3 is tested and used, so LinkedIn jobs work on Chinese pages; Instagram asks for a login only when it is missing (#934).
- Xueqiu: codes starting with 920 go to the Beijing exchange (#924); posts decode HTML entities before truncation (#779).
- YouTube: subtitle cue text is kept and metadata dropped (#864); yt-dlp honours `SSL_CERT_FILE`, so it works behind TLS proxies (#849).
- V2EX: a urllib timeout is retried once with the system curl (#902).
- GitHub: repository metadata is returned when the repo has no README (#908).
- Windows: child consoles stay hidden (#898); JSON output stays correct when stdout is not UTF-8 (#911); interactive login child processes use UTF-8 (#925).
- Skill: use the Agent Reach MCP directly when it is mounted in the session (#1021); new `agent-reach skill unlink` so setup and update stop re-linking a folder (#851); the Hermes skill is linked where Hermes reads it (#878).
- Other: after changing the browser port, browser channels work right away instead of staying paused (#918); public-first requests are not sent twice (#916); update reports a failed setup in the installed copy (#863); a non-object state ledger is recovered (#905); malformed YAML is rejected before saving config (#745); literal `-v` style flags after `--` are passed through (#840).
- 25 of 40 actions passed real acceptance before release; these shipped untested with maintainer approval: X (test login expired), Xiaohongshu (login expired), YouTube read, subtitles and transcribe (test network blocked by YouTube), Reddit subreddit (upstream returns HTML), Instagram (no login), Xiaoyuzhou transcribe (no key).

## [1.6.1] - 2026-11-01

- Several 1.6.0 cases where web search, Reddit, Xiaohongshu or Bilibili failed although the content was reachable, or reported success with empty content, are fixed.
- When another program on your computer uses the browser port, Agent Reach can use a different one; you don't have to close that program.
- A login copy that fails now says so instead of reporting success.
- On Windows, Xiaohongshu links with special characters open correctly.

### Technical changes

- Web search: every request identifies itself as `agent-reach/<version>`, so Exa's Cloudflare front no longer blocks it (#877).
- Reddit: when the site tool fails transiently (for example it returns HTML instead of data), search and read fall back to the public web (#880).
- Xiaohongshu: OpenCLI 2.0 results are mapped, so read no longer succeeds with empty fields; search and comments no longer return one empty row when there are no results (#861, #895).
- Bilibili: a QR login that saved no usable credential is no longer reported as success, and the hint now says `agent-reach login bilibili` (#866, #883).
- The dedicated browser's port is configurable with `agent-reach configure browser-port <port>`, for when another tool holds 9222 (#848).
- Login reuse: no "copied 0 cookies" record when the browser bridge is down; an explicit `login <channel> --import-existing` that copies nothing now fails clearly (#879).
- Windows: Xiaohongshu note links containing `&` can be read and their comments loaded (#860).

## [1.6.0] - 2026-10-23

- Upgrading from an older version: just send your AI the "update Agent Reach" sentence. Your keys and settings are kept, and the old program is removed for you.
- Adding a platform takes one sentence. Everything it needs is installed for you, with no admin password; you only log in or enter a key.
- Platforms that need a login, such as Xiaohongshu and X, now use Agent Reach's own browser in the background, never yours, and several AIs can search at once.
- RSS and Exa search are now part of "web". When a new version is out, your AI tells you in plain words what changed and updates only if you say yes.

1.6 is a rebuild. Agents call one command, `agent-reach`; everything Agent Reach installs or stores lives under `~/.agent-reach/`.

### Technical changes

- 28 of 40 actions passed real acceptance before release; these shipped untested with maintainer approval: Reddit (test network blocked), Instagram (rate limited), Bilibili subtitles, LinkedIn, Xueqiu hot posts/stocks (no login), Xiaoyuzhou (no key).
- Browser channels share one profile, close after ten idle minutes and reopen on demand.
- Adding a channel prepares its tools; removal clears only that site's login. Default platforms can be removed and updates won't add them back.
- Updating keeps tools that have a tested version at that version; other tools get the newest version inside their supported range.
- Public content remains public-first, with a compact capability receipt.
- Keep Xiaoyuzhou transcription; remove the extra planner and duplicate site extraction.
- Reuse existing local site sessions read-only; queries default to headless, with a visible window for human login.
- The dedicated browser is identified by the id its extension saves inside its own profile, so the user's own Chrome is never mistaken for it; a query no longer closes an open login window.
- Browser channels run queries in parallel: up to 2 per platform and 4 in total, with the rest queued instead of failing BUSY at once; login windows, logout and browser setup wait for running queries.
- Report NEED_LOGIN instead of UPSTREAM_BROKEN when not logged in: Xueqiu community (error 400016), Bilibili subtitles (no Bilibili login), LinkedIn (no LinkedIn login in the dedicated browser).
- Smoother upgrade from 1.5: install and update share one guide, install.md, which checks the version first (update.md, where 1.5 sends users, points to it); `agent-reach update` moves a pip/pipx install to uv by itself; `setup` removes the old Agent Reach program (only Agent Reach itself) and the install report explains what was kept, what changed and which old channels can be added back. Install URLs always point at the latest release.
- Upstream errors reach the agent unchanged (the original message and help); the agent tells the user which platform is temporarily unavailable, by platform name. Reach no longer replaces them with its own advice (NEED_LOGIN still gives Reach's dedicated-browser login steps).

### New

- **Unified entry**: `agent-reach <channel> <action>`, `agent-reach read <url>`, `agent-reach channels`. One JSON envelope per call, unified error codes with hints, per-call timeout, automatic fallback to the next backend.
- **Management**: `setup`, `add` / `remove <channel>`, `login` / `logout <channel>`, `doctor`, `check`, `skill`, `skill link <dir>`, `update`, `configure`, `uninstall`.
- **One-step setup**: `setup` adds every default channel through the same path as `add` (bili-cli goes into `~/.agent-reach/tools/`) and reports what works, which AIs can read the skill, optional channels and optional logins.
- **Skill placement**: one real copy at `~/.agents/skills/agent-reach/SKILL.md` (read directly by Codex, OpenCode, Cline, Warp, Zed); a link to it in the skill folder of Claude Code, OpenClaw, Hermes, Cursor, Gemini CLI, GitHub Copilot and Windsurf when installed (a copy where links are not allowed, e.g. Windows). `agent-reach skill link <dir>` covers any other AI.
- **Private upstream installs, tested versions**: tools go into `~/.agent-reach/tools/`; the user's own copies are untouched. Tools with a declared tested version install at that version, and `update` keeps them there; other tools install the newest version inside `floor` and `exclude`, which also define acceptable existing tools. `state.json` records the version actually installed and `doctor` shows it. Single-instance tools (OpenCLI) reuse the user's copy; if it is outside the supported versions, it is upgraded only with `--allow-upgrade`.
- **`add` gives a finished result**: missing prerequisites are installed without an admin password: uv (official script), ffmpeg (`imageio-ffmpeg` in a private venv), Node.js (official release under `~/.agent-reach/tools/node/` when the system has none), CloakBrowser (falling back to installed Chrome on download failure). git is no longer needed (Boss installs from a GitHub archive). The user only logs in or enters a key.
- **Login state under `~/.agent-reach/`**: CLI tool logins in `sessions/`, browser logins in a dedicated Agent Reach browser. The browser opens by itself when a channel needs it and closes after 10 minutes without use. The OpenCLI extension is loaded automatically on each CloakBrowser launch; Windows system-Chrome fallback may need one Web Store click. Only the requested site’s cookies are copied read-only from an existing connected local browser; the source remains unchanged.
- **remove cleans up**: deletes the channel's private tools nobody else uses, its CLI session, its login keys and its site cookies in the Agent Reach browser. The shared browser profile is retained for explicit logout/reuse; unused private tools are pruned.
- **Removable default channels**: `state.json` records `removed_defaults`; `setup` and `update` never add them back; `add` brings one back.
- **doctor states**: not_added, needs_setup, needs_login, unverified, ready, broken; plus `regressed` per channel (passed in the previous check, fails in the latest).
- **update** runs `uv tool install --force` on the latest release, reinstalls every added channel's tools at their declared versions (tested version when set, otherwise the newest version inside `floor`/`exclude`; also when Agent Reach itself has no new release), prunes tools no added channel uses, drops channels no longer in the registry, and refreshes the skill. `result.user_actions` lists in plain sentences what the user must do afterwards. Rollback: `uv tool install --force <previous release zip>`, then `agent-reach update --sync-only`. uv is the only supported installer. 1.5 and earlier installs are migrated on first `setup` / `update`; `config.yaml` keys are kept.
- **Update notice**: explicit `update --check` refreshes the release cache. Ordinary queries never start a background version check or update dependencies. Cached newer releases appear in `meta.update`; updating requires the user’s agreement.
- **Release notes**: every CHANGELOG version section starts with a plain summary for users in Chinese and English; it becomes the GitHub release body the AI shows users.
- Xueqiu quotes and stock search via Tencent public quotes (no login); Xueqiu community data uses a session synced from the dedicated browser with `agent-reach login xueqiu --sync`.
- YouTube `transcribe`; LinkedIn reuses OpenCLI search and job-detail in the shared dedicated browser.

### Changed

- Default channels: web (fallback only), YouTube, GitHub, V2EX, Bilibili. Optional: Xiaohongshu, Reddit, LinkedIn, BOSS Zhipin, Xiaoyuzhou, Xueqiu. Experimental: Twitter, Facebook, Instagram.
- The agent skill is generated from the channel list and replaced on every update.

### Removed

- RSS channel (agents read feeds themselves).
- xhs-cli, rdt-cli, twitter-cli backends: they read browser cookies by themselves.
- `configure --from-browser`, `twitter-cookies`, `xhs-cookies`, the old `install --channels`, the old `skill --install`, `format`, `check-update`, MCP server entry.
- `watch` (use `doctor`, which now reports `regressed`), `doctor --live` (use `check`), `browser start` (the browser opens by itself), pipx installs.

### Bug Fixes

#### BOSS Zhipin session detection

- The CLI and the dedicated browser kept separate sessions. A valid local credential could make the CLI report a successful login while browser searches returned `AUTH_EXPIRED`.
- The browser check began verifying site session availability in the dedicated profile without starting a browser or running a search. Failed probes report an unknown status.
- The runbook distinguished expired sessions from verification challenges and required the user to confirm sign-in.

#### BOSS Zhipin integration

- Added job search and full job descriptions through boss-agent-cli and a dedicated browser. Checks covered the installed tool, local browser connection, site tab and session.
- The backend moved from fork snapshot `8ff6bd3` to upstream commit `4c991b7` after #403–#407. The skill and setup guide documented manual sign-in and connection checks.
- Code 37 handling distinguished environment risk from expired sessions. Risk responses stopped requests.

## [1.3.1] - 2026-03-27

### Xueqiu fixes

- Corrected HTTP 400 handling and session detection. The homepage alone did not supply the session expected by the stock API. The historical browser import path was later retired.
- Updated the client headers and changed the trending posts endpoint from `/statuses/hot/listV3.json` to `/v4/statuses/public_timeline_by_category.json`. Parsed the nested JSON for authors, likes and text.
- Fixed URL quoting, configuration detection and diagnostics. Corrected the documentation about when authentication was required.

## [1.3.0] - 2026-03-12

### New Channels

#### V2EX
- Hot topics, node topics, topic detail + replies, user profile via public JSON API
- Zero config — no auth, no proxy, no API key required
- `get_hot_topics(limit)`, `get_node_topics(node_name, limit)`, `get_topic(id)`, `get_user(username)`

### Improvements

- Channel count: 14 → 15

---

## [1.1.0] - 2025-02-25

### New Channels

#### Instagram (removed — upstream blocked)
- ~~Read public posts and profiles via [instaloader](https://github.com/instaloader/instaloader)~~
- **Removed:** Instagram's aggressive anti-scraping measures broke all available open-source tools (instaloader, etc.). See [instaloader#2585](https://github.com/instaloader/instaloader/issues/2585). Will re-add when upstream recovers.

#### LinkedIn
- Read person profiles, company pages, and job details via [linkedin-scraper-mcp](https://github.com/stickerdaniel/linkedin-mcp-server)
- Search people and jobs via MCP, with Exa fallback
- Fallback to Jina Reader when MCP is not configured

#### BOSS Zhipin
- QR code login via [mcp-bosszp](https://github.com/mucsbr/mcp-bosszp)
- Job search and recruiter greeting via MCP
- Fallback to Jina Reader for reading job pages

### Improvements

- Channel count: 9 → 12
- `agent-reach doctor` now detects all 12 channels
- CLI: added `search-linkedin`, `search-bosszhipin` subcommands
- Updated install guide with setup instructions for new channels

---

## [1.0.0] - 2025-02-24

### Initial Release

- 9 channels: Web, Twitter/X, YouTube, Bilibili, GitHub, Reddit, XiaoHongShu, RSS, Exa Search
- CLI with `read`, `search`, `doctor`, `install` commands
- Unified channel interface — each platform is a single pluggable Python file
- Auto-detection of local vs server environments
- Built-in diagnostics via `agent-reach doctor`
- Skill registration for Claude Code / OpenClaw / Cursor
