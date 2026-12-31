"""Public Python interface for querying Coco and writing channel adapters.

Calls return ordinary dictionaries. Only the CLI prints, changes PATH or applies
the saved proxy to the process environment.
"""

from __future__ import annotations

from agent_reach.channels import get_all_channels, get_channel
from agent_reach.channels.base import Action, Channel, Param
from agent_reach.runtime.dispatch import DEFAULT_TIMEOUT, find_action, run_action
from agent_reach.runtime.result import BAD_INPUT, ReachError, envelope, make_item
from agent_reach.runtime.sessions import has_login_state

__all__ = [
    "Action", "Channel", "Param", "ReachError", "make_item",
    "list_channels", "read", "run",
]


def run(
    channel: str | Channel,
    action: str,
    *,
    backend: str | None = None,
    timeout: float | None = None,
    **params: object,
) -> dict:
    """Run a registered channel by name or pass a local Channel instance.

    For example, run("github", "search", query="sqlite", limit=3).
    Check result["ok"] before consuming result["items"] or result["error"].
    """
    if isinstance(channel, str):
        selected = get_channel(channel)
        if selected is None:
            return envelope(channel=channel, action=action, error=ReachError(
                BAD_INPUT, f"Unknown channel '{channel}'. Use list_channels() to see available channels."
            ))
        channel = selected
    if timeout is None:
        spec = find_action(channel, action)
        timeout = spec.timeout if spec and spec.timeout is not None else DEFAULT_TIMEOUT
    return run_action(channel, action, params, timeout=timeout, only_backend=backend)


def read(url: str, *, backend: str | None = None, timeout: float | None = None) -> dict:
    """Route a URL to a registered reader, falling back to the generic web reader."""
    if not isinstance(url, str) or not url.strip():
        return envelope(channel=None, action="read", error=ReachError(BAD_INPUT, "A URL is required."))
    url = url.strip()
    readers = [ch for ch in get_all_channels() if find_action(ch, "read")]
    web = next((ch for ch in readers if ch.name == "web"), None)
    target = next((ch for ch in readers if ch.name != "web" and ch.can_handle(url)), web)
    if target is None:
        return envelope(channel=None, action="read", error=ReachError(BAD_INPUT, "No channel can read this URL."))
    if target.name == "reddit" and backend in ("jina", "exa") and web:
        target = web
    return run(target, "read", target=url, backend=backend, timeout=timeout)


def action_usage(channel: Channel, action: Action) -> str:
    """Build the CLI usage string from the same parameters used by the dispatcher."""
    parts = ["agent-reach", channel.name, action.name]
    for p in action.params:
        parts.append(f"<{p.name}>" if p.required else f"[--{p.name} {p.name.upper()}]")
    return " ".join(parts)


def _login_info(ch: Channel) -> dict | None:
    if ch.login_url:
        return {"via": "browser", "logged_in": None, "command": f"agent-reach login {ch.name}"}
    if ch.session:
        return {"via": "session", "logged_in": has_login_state(ch.session), "command": f"agent-reach login {ch.name}"}
    return None


def describe_channel(ch: Channel) -> dict:
    """Return one serializable catalog entry without starting any tools."""
    return {
        "name": ch.name,
        "description": ch.description,
        "level": ch.level,
        "login": _login_info(ch),
        "actions": [
            {
                "name": a.name,
                "help": a.help,
                "usage": action_usage(ch, a),
                "params": [
                    {
                        "name": p.name,
                        "help": p.help,
                        "required": p.required,
                        "type": p.type.__name__,
                        "default": p.default,
                    }
                    for p in a.params
                ],
                "backends": [label for label, _ in a.backends],
                "public_web": list(a.public_web),
            }
            for a in ch.actions
        ],
    }


def list_channels() -> list[dict]:
    """Get the CLI's channel catalog without network requests or setup."""
    return [describe_channel(ch) for ch in get_all_channels()]
