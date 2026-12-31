"""Describe channel access and render the setup receipt without making live requests."""

import json
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlsplit

from agent_reach.utils.url import host_matches

from .result import BAD_INPUT, ReachError


@dataclass(frozen=True)
class _Guide:
    """Optional copy for the setup table. New channels work without an entry."""

    label: str
    public: str
    sign_in: str = "—"
    limits: tuple[str, ...] = ()


_GUIDES = {
    "eu": _Guide(
        "European data portal", "Public dataset metadata from data.europa.eu, searchable by country and language",
        limits=("Descriptions may be machine translated. Dataset files stay with their publishers.",),
    ),
    "web": _Guide("Web", "Search and read public pages"),
    "github": _Guide("GitHub", "Repositories, README files, issues, pull requests and comments"),
    "youtube": _Guide(
        "YouTube", "Video search, descriptions and available captions",
        limits=("Read returns video details. There is no comments action.",
                "Captions depend on available tracks. Transcription requires a provider key and quota."),
    ),
    "bilibili": _Guide(
        "Bilibili", "Video search, descriptions and statistics", "Subtitles",
        ("Read returns video details. There is no comments action.",
         "Subtitles cover the first part of a video and depend on available tracks."),
    ),
    "xiaoyuzhou": _Guide("Xiaoyuzhou", "Episode information. Transcription requires a Groq key"),
    "v2ex": _Guide(
        "V2EX", "Topics and public replies",
        limits=("Check pagination and reply counts before reporting a complete discussion.",),
    ),
    "reddit": _Guide(
        "Reddit", "Indexed posts and some comments", "Site search and community feeds",
        ("Only returned comments are available. The thread may be incomplete.",),
    ),
    "twitter": _Guide(
        "X / Twitter", "Search snippets and some public posts", "Site search, timelines and replies",
        ("A thread may include only some replies. Posting is unavailable.",),
    ),
    "xiaohongshu": _Guide(
        "Xiaohongshu", "Indexed titles, links and authors", "Site search, notes and comments",
        ("Only loaded descriptions, comments and replies are available.",),
    ),
    "instagram": _Guide(
        "Instagram", "Indexed profile details", "User search, profiles and posts",
        ("Search finds users. Individual post lookup and comments are unavailable.",),
    ),
    "facebook": _Guide(
        "Facebook", "Search snippets", "Site search and profiles",
        ("Individual post lookup and comment export are unavailable.",),
    ),
    "linkedin": _Guide(
        "LinkedIn", "Public job listings and descriptions", "Site search",
        ("The channel covers jobs only. Some listings restrict access.",),
    ),
    "boss": _Guide(
        "BOSS Zhipin", "Indexed job titles and links", "Job search and descriptions",
        ("Some job details may remain restricted after sign-in.",),
    ),
    "xueqiu": _Guide("Xueqiu", "Stock search and quotes", "Trending posts and stocks"),
}

_STATUS_LABELS = {
    "not_added": "available to add", "needs_setup": "setup required",
    "unverified": "awaiting a live check", "ready": "verified",
    "search_ready": "search verified", "needs_login": "sign-in required",
    "cooldown": "rate limited", "needs_user_action": "waiting for user verification",
    "broken": "last check failed",
}


def _local_greeting() -> str:
    hour = datetime.now().hour
    if 5 <= hour < 12:
        return "Good morning!"
    if 12 <= hour < 18:
        return "Good afternoon!"
    return "Good evening!"


def _display_name(name: str) -> str:
    return _GUIDES[name].label if name in _GUIDES else name


def _upgrade_lines(result: dict) -> list[str]:
    """Explain changes and any manual steps for users coming from 1.5."""
    migration = result.get("migration")
    if not migration:
        return []
    lines = [
        "**Upgraded from Agent Reach 1.5**", "",
        "- Your keys and settings are preserved.",
        "- Use Web for search and reading. Separate RSS and Exa channels were retired.",
        "- Browser channels can reuse a site's session from connected Chrome on first use.",
        "- Independently installed tools such as twitter-cli and bili are still installed.",
    ]
    suggested = [_display_name(n) for n in migration.get("suggested_channels") or []]
    if suggested:
        lines.append(f"- You can add {', '.join(suggested)} again with `agent-reach add <channel>`.")
    old = result.get("old_copies") or {}
    if old.get("removed"):
        lines.append("- The previous installation was removed.")
    for item in old.get("failed") or []:
        from .legacy import manual_command

        lines.append(f"- To remove the previous installation, run `{manual_command(item)}`.")
    return lines + [""]


def installation_report(result: dict) -> str:
    """Render the same short Markdown receipt for setup, JSON and the saved file."""
    def cell(value: str) -> str:
        return str(value).replace("|", r"\|").replace("\n", " ")

    entries = result["capability_summary"]["channels"]
    installs = {row["channel"]: row for row in result["default_channels"]}
    installed = sum(bool(row["ok"]) for row in installs.values())
    status = "complete" if installed == len(installs) else "incomplete"
    lines = [
        _local_greeting(), "",
        f"**Coco {result['version']} setup {status}.** "
        f"{installed} of {len(installs)} selected default channels installed.", "",
        *_upgrade_lines(result),
        "Public sources may provide the following information. Availability varies by request.", "",
        "| Platform | Public access | May need sign-in |", "|---|---|---|",
    ]
    for entry in sorted(entries, key=lambda item: item["level"] != "default"):
        name = entry["channel"]
        label = _display_name(name)
        item = installs.get(name)
        if entry["level"] == "default":
            if item and not item["ok"]:
                label += f" — Setup failed ({item.get('error', {}).get('code', 'UNKNOWN')})"
            elif not item:
                label += " (previously removed)"
        elif entry["reach_status"] in {"needs_setup", "needs_login", "cooldown", "needs_user_action", "broken"}:
            label += f" ({_STATUS_LABELS[entry['reach_status']]})"
        guide = _GUIDES.get(name)
        login = guide.sign_in if guide else "—"
        lines.append("| " + " | ".join(map(cell, (label, entry["public_access"], login))) + " |")
    verified = [
        f"{_display_name(entry['channel'])} ({', '.join(entry['verified_actions'])})"
        for entry in entries if entry["verified_actions"]
    ]
    lines += ["", "Verified by live checks — " + ", ".join(verified) if verified else "No actions verified yet."]
    lines += [
        "Run `agent-reach check <channel> --text` for a live test.", "",
        "A browser channel may reuse an existing session for that site. Sign in yourself only if needed.",
    ]
    return "\n".join(lines) + "\n"


def capability_summary(channels, statuses) -> dict:
    """Separate possible public access, declared actions and local verification."""
    by_name = {entry["channel"]: entry for entry in statuses}
    entries = []
    message = ["Try public sources first. Sign in only when the requested action requires it."]
    for ch in channels:
        current = by_name.get(ch.name, {})
        status = current.get("status", "unverified")
        names = [action.name for action in ch.actions]
        can_login = bool(ch.login_url or ch.login_argv)
        auth_actions = {"bilibili": ["subtitle"], "xueqiu": ["hot_posts", "hot_stocks"]}.get(
            ch.name, names if can_login else [])
        guide = _GUIDES.get(ch.name, _Guide(ch.name, "Try public search and page reading first."))
        entries.append({
            "channel": ch.name,
            "level": ch.level,
            "reach_status": status,
            "verified_actions": current.get("verified_actions", []),
            "actions": [{"action": action.name, "detail": action.help} for action in ch.actions],
            "public_access": guide.public,
            "authentication": {
                "when": "only_if_required",
                "may_enable_actions": [name for name in auth_actions if name in names],
                "note": "Reuse an authorized session if available. If sign-in is required, "
                        "let the user sign in and then verify the requested action.",
            },
            "limits": list(guide.limits),
        })
        message.append(
            f"{guide.label} ({_STATUS_LABELS.get(status, status)}) — {guide.public.rstrip('.')}. "
            f"Actions include {', '.join(names)}. {' '.join(guide.limits)}".rstrip()
        )
    return {
        "policy": "public_first; login_only_for_remaining_task_when_required",
        "evidence_note": "Public access varies by network and content. Verify actions locally. "
                         "A timeout, HTTP 403 or verification page alone cannot establish a need to sign in.",
        "channels": entries,
        "message": "\n".join(message),
    }


def cdp_url():
    from .browser import CDP_URL
    return validate_cdp(CDP_URL)


def validate_cdp(value):
    try:
        u = urlsplit(value)
        valid = (u.scheme == 'http' and u.hostname in {'localhost', '127.0.0.1', '::1'}
                 and u.port and not u.username and not u.password and not u.query
                 and not u.fragment and u.path in ('', '/'))
    except (TypeError, ValueError):
        valid = False
    if not valid:
        raise ReachError(BAD_INPUT, 'CDP must be a loopback HTTP address with an explicit port')
    return value.rstrip('/')


def cdp_status():
    url = cdp_url()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(url + '/json/list', timeout=2) as resp:
            tabs = json.loads(resp.read(1024 * 1024))
        found = isinstance(tabs, list) and any(
            isinstance(t, dict) and t.get('type') == 'page'
            and host_matches(t.get('url', ''), 'zhipin.com') for t in tabs)
        return {'endpoint': url, 'connected': isinstance(tabs, list), 'boss_tab_present': bool(found)}
    except (OSError, ValueError):
        return {'endpoint': url, 'connected': False, 'boss_tab_present': False}


def require_boss_cdp():
    from . import browser, session_reuse
    session_reuse.prepare("boss")
    if not cdp_status()['boss_tab_present']:
        browser.open_url('https://www.zhipin.com/web/geek/jobs')
    browser.touch()
    return browser.CDP_URL
