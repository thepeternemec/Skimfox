"""Unified entry for Agent Reach.

Agent commands:      <channel> <action>, read <url>, channels
Management commands: setup, add, remove, login, logout, browser, skill, doctor,
                     check, update, uninstall, configure, version

By default each command prints one JSON object to stdout so agents never parse prose; logs
go to stderr. Exit code 0 = ok, 1 = error. Exceptions for humans: `help`, and
`--text` on channels / setup / doctor / check. `login` shows the upstream's interactive
output (QR codes, prompts) on stderr so stdout still carries only the JSON.

When a newer release is known (cached by an explicit update --check), every JSON object carries meta.update = {current, latest, notes}.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from typing import Dict, List, Optional, Sequence, cast

from agent_reach import api
from agent_reach.channels import get_all_channels, get_channel
from agent_reach.channels.base import Action, Channel
from agent_reach.utils.process import utf8_subprocess_env

from . import browser
from .dispatch import DEFAULT_TIMEOUT, find_action
from .result import (
    BAD_INPUT,
    DEFAULT_HINTS,
    NEED_SETUP,
    SCHEMA_VERSION,
    UPSTREAM_BROKEN,
    ReachError,
    envelope,
)
from .sessions import clear_session, has_login_state, import_legacy_state, session_env

_MANAGEMENT = (
    "setup", "add", "remove", "update", "doctor", "uninstall", "configure", "version",
)

#: Budget for rebuilding a session after a native login exited 0 with no credential.
_RECOVER_TIMEOUT = 30.0

HELP = """Coco | Agent Reach

Discover
  agent-reach channels [NAME] [--text]    List platforms or inspect one platform
  agent-reach <channel> <action> --help   Show arguments, defaults and backends
  agent-reach version                     Show the version and installation method

Query
  agent-reach eu search "pistes cyclables Paris" --country fr --lang fr --limit 3
  agent-reach github search "sqlite" --limit 3
  agent-reach read https://github.com/thepeternemec/Coco
  agent-reach <channel> <action> [args] [--backend NAME] [--timeout SECONDS]

  Commands return JSON unless you request help or text. For supported actions,
  --backend public-web limits the request to public results.

Manage
  agent-reach doctor [--text]             Inspect local status offline
  agent-reach check [channel] [--text]    Test live access. Use --search for search only
  agent-reach setup [--text]              Install default tools and link the agent skill
  agent-reach add|remove <channel>        Manage a channel and its private tools
  agent-reach login|logout <channel>      Sign in yourself or clear the saved session
  agent-reach browser setup|status|stop   Manage the dedicated browser
  agent-reach browser profiles|use ID     Inspect or choose a connected browser
  agent-reach skill [link|unlink <dir>]   Inspect or manage agent instructions
  agent-reach configure <key>             Set groq-key, openai-key, proxy, github-token or browser-port
  agent-reach update [--check]            Upgrade or check for a Coco release
  agent-reach uninstall [--dry-run]       Remove managed files or preview removal
"""


def unified_channels() -> List[Channel]:
    """Compatibility entry point used by release tools."""
    return get_all_channels()


def _mgmt(action: str, fn, *args, **kwargs) -> int:
    """Run a management function and print {schema_version, ok, action, result, error}."""
    try:
        result, error = fn(*args, **kwargs), None
    except ReachError as err:
        result = None
        error = {"code": err.code, "message": err.message, "hint": err.hint or DEFAULT_HINTS.get(err.code, "")}
    return _emit({"schema_version": SCHEMA_VERSION, "ok": error is None, "action": action,
                  "result": result, "error": error})


class _ArgError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    """argparse that raises instead of printing usage and exiting."""

    def error(self, message: str):
        raise _ArgError(message)


#: Attach meta.update to JSON output (off for `update`, which reports versions itself).
_SHOW_NOTICE = True


def _emit(payload: dict) -> int:
    if _SHOW_NOTICE:
        from .update_notice import notice

        info = notice()
        if info:
            meta = payload.get("meta")
            payload["meta"] = {**(meta if isinstance(meta, dict) else {}), "update": info}
    output = json.dumps(payload, ensure_ascii=False)
    try:
        output.encode(getattr(sys.stdout, "encoding", None) or "utf-8")
    except UnicodeEncodeError:
        output = json.dumps(payload, ensure_ascii=True)
    sys.stdout.write(output + "\n")
    sys.stdout.flush()
    return 0 if payload.get("ok") else 1


def _bad_input(channel: Optional[str], action: Optional[str], message: str) -> int:
    return _emit(envelope(channel=channel, action=action, error=ReachError(BAD_INPUT, message)))


def _backend_choices(action: Action) -> list[str]:
    return [label for label, _ in action.backends] + (["public-web"] if action.public_web else [])


def _channel_help(channel: Channel, action: Optional[Action] = None) -> int:
    lines = [f"{channel.name} ({channel.level})  {channel.description}"]
    for entry in (action,) if action else channel.actions:
        lines.extend(["", api.action_usage(channel, entry), f"  {entry.help}"])
        if action:
            for param in entry.params:
                flag = f"<{param.name}>" if param.required else f"--{param.name}"
                default = f", default {param.default}" if param.default is not None else ""
                lines.append(f"  {flag:<16} {param.help} ({param.type.__name__}{default})")
            lines.append(f"  --backend        {', '.join(_backend_choices(entry))}")
            lines.append(f"  --timeout        seconds (default {entry.timeout or DEFAULT_TIMEOUT:g})")
    if not action:
        lines += ["", "Append --help to an action to see its arguments and backends."]
    print("\n".join(lines))
    return 0


def _parse_action_args(action: Action, args: Sequence[str]) -> Dict[str, object]:
    parser = _Parser(prog=action.name, add_help=False)
    for p in action.params:
        if p.required:
            # Join extra words so an unquoted multi-word query still works.
            parser.add_argument(p.name, nargs="+" if p.type is str else None)
        else:
            parser.add_argument(f"--{p.name}", dest=p.name, default=None)
    parser.add_argument("--backend", choices=_backend_choices(action))
    parser.add_argument("--timeout", type=float)
    ns = vars(parser.parse_args(list(args)))
    for p in action.params:
        if p.required and p.type is str and isinstance(ns.get(p.name), list):
            ns[p.name] = " ".join(ns[p.name])
    return ns


def _cmd_action(channel: Channel, args: Sequence[str]) -> int:
    if len(args) == 1 and args[0] in ("-h", "--help"):
        return _channel_help(channel)
    if not args or args[0].startswith("-"):
        valid = ", ".join(a.name for a in channel.actions)
        return _bad_input(channel.name, None, f"missing action for {channel.name}; valid: {valid}")
    action = find_action(channel, args[0])
    if action is None:
        return _emit(api.run(channel, args[0]))
    options = args[1:args.index("--")] if "--" in args else args[1:]
    if "-h" in options or "--help" in options:
        return _channel_help(channel, action)
    try:
        ns = _parse_action_args(action, args[1:])
    except _ArgError as exc:
        return _bad_input(channel.name, action.name, f"{exc}; usage: {api.action_usage(channel, action)}")
    timeout = cast(Optional[float], ns.pop("timeout"))
    backend = cast(Optional[str], ns.pop("backend"))
    return _emit(api.run(channel, action.name, timeout=timeout, backend=backend, **ns))


def _cmd_read(args: Sequence[str]) -> int:
    parser = _Parser(prog="read", add_help=False)
    parser.add_argument("url")
    parser.add_argument("--backend", default=None)
    parser.add_argument("--timeout", type=float)
    try:
        ns = parser.parse_args(list(args))
    except _ArgError as exc:
        return _bad_input(None, "read", f"{exc}; usage: agent-reach read <url>")
    return _emit(api.read(ns.url, backend=ns.backend, timeout=ns.timeout))


def _cmd_channels(args: Sequence[str]) -> int:
    parser = _Parser(prog="channels", add_help=False, allow_abbrev=False)
    parser.add_argument("name", nargs="?")
    parser.add_argument("--text", action="store_true")
    try:
        ns = parser.parse_args(list(args))
    except _ArgError as exc:
        return _bad_input(None, "channels", str(exc))
    if ns.name is not None:
        channel = get_channel(ns.name)
        if channel is None:
            return _bad_input(None, "channels", f"Unknown channel '{ns.name}'. Run agent-reach channels --text.")
        if ns.text:
            return _channel_help(channel)
        channels = [api.describe_channel(channel)]
    elif ns.text:
        print(f"{'CHANNEL':<15} {'LEVEL':<14} ACTIONS")
        for ch in get_all_channels():
            print(f"{ch.name:<15} {ch.level:<14} {', '.join(a.name for a in ch.actions)}")
        print("\nRun agent-reach channels <channel> --text for usage.")
        return 0
    else:
        channels = api.list_channels()
    return _emit(
        {
            "schema_version": SCHEMA_VERSION,
            "ok": True,
            "commands": {
                "read": "agent-reach read <url>  (picks the channel from the URL)",
                "action": "agent-reach <channel> <action> [args] [--timeout SECONDS]",
            },
            "channels": channels,
        }
    )


def _cmd_check(args: Sequence[str]) -> int:
    from . import manage

    parser = _Parser(prog="check", add_help=False)
    parser.add_argument("channels", nargs="*")
    parser.add_argument("--text", action="store_true")
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--search", action="store_true", help="Verify search/jobs through the normal route only")
    try:
        ns = parser.parse_args(list(args))
        out = manage.run_checks(ns.channels or None, timeout=ns.timeout, search_only=ns.search)
    except _ArgError as exc:
        return _bad_input(None, "check", str(exc))
    except ReachError as err:
        return _bad_input(None, "check", err.message)
    if ns.text:
        by_action: Dict[tuple, bool] = {}
        for r in out["results"]:
            mark = "PASS" if r["passed"] else "FAIL"
            why = "" if r["passed"] else f"  {r['error']['code']}: {r['error']['message']}"
            sys.stdout.write(f"{mark}  {r['channel']} {r['action']} [{r['backend']}] {r['elapsed_ms']}ms{why}\n")
            key = (r["channel"], r["action"])
            by_action[key] = by_action.get(key, False) or r["passed"]
        sys.stdout.write(f"\n{sum(by_action.values())}/{len(by_action)} actions working\n")
        return 0 if out["ok"] else 1
    return _emit({"schema_version": SCHEMA_VERSION, **out})


def _cmd_doctor(args: Sequence[str]) -> int:
    from . import manage

    parser = _Parser(prog="doctor", add_help=False)
    parser.add_argument("--text", action="store_true")
    try:
        ns = parser.parse_args(list(args))
    except _ArgError as exc:
        return _bad_input(None, "doctor", str(exc))
    if not ns.text:
        return _mgmt("doctor", manage.doctor)
    result = manage.doctor()
    sys.stdout.write(f"Agent Reach {result['version']}\n\n")
    for c in result["channels"]:
        extra = "; ".join(c["problems"]) or c.get("hint", "")
        if c["regressed"]:
            extra = f"REGRESSED (worked at the previous check) {extra}"
        sys.stdout.write(f"{c['status']:<12} {c['channel']:<12} {c['level']:<13} {extra}\n")
    if result["tools"]:
        sys.stdout.write("\nTools\n")
        for t in result["tools"]:
            sys.stdout.write(f"{t['tool']:<16} {str(t.get('version') or '?'):<12} {t.get('owner', '')}\n")
    return 0


def _cmd_skill(args: Sequence[str]) -> int:
    from . import manage

    if not args:
        return _mgmt("skill", manage.skill_status)
    if args[0] not in ("link", "unlink") or len(args) != 2:
        return _bad_input(None, "skill", "usage: agent-reach skill [link|unlink <skills-dir>]")
    if args[0] == "unlink":
        return _mgmt("skill unlink", manage.unlink_skill, args[1])
    return _mgmt("skill link", manage.link_skill, args[1])


def _cmd_management(head: str, args: Sequence[str]) -> int:
    from agent_reach import __version__

    from . import manage

    parser = _Parser(prog=head, add_help=False)
    if head == "setup":
        parser.add_argument("--text", action="store_true")
    elif head in ("add", "remove"):
        parser.add_argument("channel")
        if head == "add":
            parser.add_argument("--allow-upgrade", action="store_true")
    elif head == "update":
        parser.add_argument("--check", action="store_true")
        parser.add_argument("--sync-only", action="store_true")
    elif head == "uninstall":
        parser.add_argument("--dry-run", action="store_true")
    elif head == "configure":
        parser.add_argument("key")
        parser.add_argument("value", nargs="?")
        parser.add_argument("--stdin", action="store_true")
    try:
        ns = parser.parse_args(list(args))
    except _ArgError as exc:
        return _bad_input(None, head, str(exc))
    if head == "setup":
        if ns.text:
            try:
                result = manage.setup()
            except ReachError as err:
                sys.stdout.write(f"Setup incomplete. {err.code} {err.message}\n{err.hint or ''}\n")
                return 1
            sys.stdout.write(result['installation_report']['markdown'])
            report = result['installation_report']
            if report.get('path'):
                sys.stdout.write(f"\nReport saved to {report['path']}\n")
            if report.get('write_error'):
                sys.stdout.write(f"\n{report['write_error']}\n")
            return 0 if all(row['ok'] for row in result['default_channels']) else 1
        return _mgmt(head, manage.setup)
    if head == "add":
        return _mgmt(head, manage.add, ns.channel, allow_upgrade=ns.allow_upgrade)
    if head == "remove":
        return _mgmt(head, manage.remove, ns.channel)
    if head == "update":
        if ns.sync_only:
            return _mgmt(head, manage.sync)
        return _mgmt(head, manage.update, check_only=ns.check)
    if head == "uninstall":
        return _mgmt(head, manage.uninstall, dry_run=ns.dry_run)
    if head == "configure":
        value = ns.value
        if ns.stdin:
            if sys.stdin.isatty() and ns.key.endswith("-key"):
                import getpass

                value = getpass.getpass(f"{ns.key}: ").strip()
            else:
                value = sys.stdin.read().strip()
        elif value is None and sys.stdin.isatty():
            import getpass

            value = getpass.getpass(f"{ns.key}: ").strip()
        return _mgmt(head, manage.configure, ns.key, value or "")
    return _mgmt(head, lambda: {"version": __version__, "install_method": manage.install_method()})


def _apply_saved_proxy() -> None:
    """Use the proxy saved by `configure proxy` unless the shell already sets one."""
    # Local browser/MCP endpoints must never be sent through the outbound proxy.
    bypass = list(dict.fromkeys(x.strip() for key in ("NO_PROXY", "no_proxy")
                               for x in os.environ.get(key, "").split(",") if x.strip()))
    for host in ("localhost", "127.0.0.1", "::1"):
        if host not in bypass:
            bypass.append(host)
    os.environ["NO_PROXY"] = os.environ["no_proxy"] = ",".join(bypass)
    if os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy"):
        return
    try:
        from agent_reach.config import Config

        proxy = Config(read_only=True).get("proxy")
    except Exception:  # noqa: BLE001
        return
    if proxy:
        os.environ["HTTPS_PROXY"] = os.environ["HTTP_PROXY"] = str(proxy)


def _login_channel(cmd: str, args: Sequence[str]):
    parser = _Parser(prog=cmd, add_help=False)
    parser.add_argument("channel")
    if cmd == "login":
        parser.add_argument("--import-existing", action="store_true")
        parser.add_argument("--sync", action="store_true")
    ns = parser.parse_args(list(args))
    ch = get_channel(ns.channel)
    if ch is None:
        raise _ArgError(f"unknown channel: {ns.channel}")
    if cmd == "logout" and not (ch.session or ch.logout_keys or ch.login_url):
        hint = " Log out in the Agent Reach browser window instead." if ch.login_url else ""
        raise _ArgError(f"{ch.name} has no login state managed by Agent Reach.{hint}")
    if cmd == "login" and not (ch.session or ch.login_url):
        raise _ArgError(f"{ch.name} has no login managed by Agent Reach")
    return ch, ns


def _cmd_login(args: Sequence[str]) -> int:
    try:
        ch, ns = _login_channel("login", args)
    except _ArgError as exc:
        return _bad_input(None, "login", str(exc))
    if ns.import_existing and ch.login_url:
        from . import session_reuse
        return _mgmt("reuse login", session_reuse.prepare, ch.name, force=True)
    if ns.import_existing and ch.session:
        copied = import_legacy_state(ch.session, ch.legacy_state)
        if copied:
            return _emit(envelope(channel=ch.name, action="login", backend=ch.session,
                                  items=[{"imported": copied}]))
    if ch.login_url and not ns.sync:
        try:
            from . import manage
            manage.add(ch.name)
            from .browser_binding import exclusive_browser
            with exclusive_browser():  # opening the window may restart the browser
                browser.start(ch.login_url)
            from . import state
            state.mutate(lambda data: data.setdefault("session_reuse", {}).__setitem__(ch.name, {"source": "manual", "at": state.now()}))
        except ReachError as err:
            return _emit(envelope(channel=ch.name, action="login", error=err))
        from . import manage

        nxt = manage.browser_login_next(ch)
        return _emit(envelope(channel=ch.name, action="login", backend="agent-reach-browser",
                              items=[{"opened": ch.login_url, "next": nxt}]))
    try:
        synced = ch.sync_login()
    except ReachError as err:
        return _emit(envelope(channel=ch.name, action="login", error=err))
    if synced is not None:
        return _emit(envelope(channel=ch.name, action="login", backend="agent-reach-browser", items=[synced]))
    if not ch.login_argv:
        return _bad_input(ch.name, "login", f"{ch.name} has nothing to sync; just log in in the Agent Reach browser")
    from .tools import resolve

    exe = resolve(ch.login_argv[0])
    if not exe:
        return _emit(envelope(channel=ch.name, action="login", error=ReachError(
            NEED_SETUP, f"{ch.login_argv[0]} is not installed", hint=f"Run `agent-reach add {ch.name}` first.")))
    from .browser import CDP_URL
    from .sessions import session_dir

    argv = [a.replace("{session}", str(session_dir(ch.session))).replace("{cdp_url}", CDP_URL)
            for a in ch.login_argv[1:]]
    env = utf8_subprocess_env()
    if ch.session_home:
        env.update(session_env(ch.session))
    # Interactive: the user sees the QR code / prompts on stderr; stdout stays JSON.
    code = subprocess.call([exe, *argv], env=env, stdout=sys.stderr, stderr=sys.stderr)
    if code == 0 and not has_login_state(ch.session) and ch.recover_login(_RECOVER_TIMEOUT):
        # The upstream CLI claimed success but saved nothing; the channel rebuilt
        # the session from a connected browser instead of asking for another scan.
        if has_login_state(ch.session):
            return _emit(envelope(channel=ch.name, action="login", backend=ch.session,
                                  items=[{"logged_in": True, "recovered_from": "local-browser"}]))
    if code != 0 or not has_login_state(ch.session):
        return _emit(envelope(channel=ch.name, action="login",
                              error=ReachError(UPSTREAM_BROKEN, f"login did not complete (exit {code})",
                                               hint=ch.login_upstream_hint or None)))
    from . import state
    state.mutate(lambda data: data.setdefault("session_reuse", {}).__setitem__(ch.name, {"source": "manual", "at": state.now()}))
    return _emit(envelope(channel=ch.name, action="login", backend=ch.session, items=[{"logged_in": True}]))


def _cmd_logout(args: Sequence[str]) -> int:
    try:
        ch, _ = _login_channel("logout", args)
    except _ArgError as exc:
        return _bad_input(None, "logout", str(exc))
    removed = clear_session(ch.session) if ch.session else False
    if ch.login_url:
        from . import manage, state
        browser.clear_site(manage.site_domains(ch))
        # Retired per-site snapshots must not revive a login after logout.
        legacy = state.root() / "sessions" / (ch.name + "-cloak")
        if state.owned_path(legacy):
            manage._remove(legacy)
        def forget(saved):
            saved["checks"].pop(ch.name, None)
            saved.setdefault("session_reuse", {})[ch.name] = {"blocked": True, "at": state.now()}
            saved.get("reuse_sources", {}).pop(ch.name, None)
            saved.setdefault("session_migrations", {})[ch.name] = {"at": state.now(), "logged_out": True}
            saved.setdefault("session_revisions", {})[ch.name] = state.now()
        state.mutate(forget)
        removed = True
    if ch.logout_keys:
        from agent_reach.config import Config

        cfg = Config()
        for key in ch.logout_keys:
            if cfg.get(key):
                cfg.delete(key)
                removed = True
    if not ch.login_url:
        from . import state
        state.mutate(lambda data: data.setdefault("session_reuse", {}).__setitem__(ch.name, {"blocked": True, "at": state.now()}))
    return _emit(envelope(channel=ch.name, action="logout", backend=ch.session or "config", items=[{"removed": removed}]))


def _cmd_browser(args: Sequence[str]) -> int:
    parser = _Parser(prog="browser", add_help=False)
    parser.add_argument("op", choices=("setup", "status", "stop", "profiles", "use"))
    parser.add_argument("--retry-cloak", action="store_true")
    parser.add_argument("profile", nargs="?")
    try:
        ns = parser.parse_args(list(args))
        if ns.retry_cloak and ns.op != "setup":
            raise _ArgError("--retry-cloak applies only to browser setup")
        if ns.op in ("profiles", "use"):
            from . import session_reuse
            if ns.op == "use":
                if not ns.profile:
                    raise _ArgError("browser use requires a connected profile ID")
                return _mgmt("browser use", session_reuse.use, ns.profile)
            return _mgmt("browser profiles", lambda: {"profiles": session_reuse.profiles()})
        if ns.profile:
            raise _ArgError("a profile ID applies only to browser use")
        if ns.op in ("setup", "stop"):
            from .browser_binding import exclusive_browser
            def run(fn, **kw):
                with exclusive_browser():
                    return fn(**kw)
            if ns.op == "setup":
                return _mgmt("browser setup", run, browser.setup, retry_cloak=ns.retry_cloak)
            return _mgmt("browser stop", run, browser.stop)
        return _mgmt("browser " + ns.op, getattr(browser, ns.op))
    except _ArgError as exc:
        return _bad_input(None, "browser", str(exc))


def main(argv: Sequence[str]) -> int:
    global _SHOW_NOTICE

    if not argv or argv[0] in ("help", "-h", "--help"):
        sys.stdout.write(HELP)
        return 0
    from . import tools

    tools.extend_path()
    _SHOW_NOTICE = argv[0] != "update"
    _apply_saved_proxy()
    head, rest = argv[0], argv[1:]
    if head == "channels":
        return _cmd_channels(rest)
    if head == "check":
        return _cmd_check(rest)
    if head == "read":
        return _cmd_read(rest)
    if head == "login":
        return _cmd_login(rest)
    if head == "logout":
        return _cmd_logout(rest)
    if head == "browser":
        return _cmd_browser(rest)
    if head == "doctor":
        return _cmd_doctor(rest)
    if head == "skill":
        return _cmd_skill(rest)
    if head in _MANAGEMENT:
        return _cmd_management(head, rest)
    channel = get_channel(head)
    if channel is None:
        return _bad_input(None, head, f"unknown command or channel: {head}; run `agent-reach help`")
    return _cmd_action(channel, rest)
