# Maintenance

| Task | Command and expected effect |
| --- | --- |
| Inspect local state | `skimfox doctor --text` shows local status and installed versions offline. |
| Test a channel | `skimfox check <channel> --text` makes live requests. Add `--search` to test search or job listings only. |
| Check for a release | `skimfox update --check` asks GitHub and refreshes the local notice. |
| Update | With the user's agreement, `skimfox update` updates the installed release, channel tools and skill. For an editable checkout, update the source with Git. |
| Manage the browser | `skimfox browser status`, `skimfox browser setup` and `skimfox browser stop` inspect, prepare and stop the dedicated browser. After resolving a failed download, use `skimfox browser setup --retry-cloak`. |
| Set a key or proxy | Use `skimfox configure <key>` with `groq-key`, `openai-key`, `github-token` or `proxy`. Have the user enter the value privately. |
| Resolve a port conflict | Leave the application using port 9222 running. With the user's agreement, run `skimfox configure browser-port <free-port>`. |
| Uninstall | Show `skimfox uninstall --dry-run` and get confirmation before `skimfox uninstall`. Review the returned instructions for removing the program. |

Identify the failed step before acting. A dependency download, browser connection, sign-in, page load and rate limit each have a different remedy. A timeout alone cannot establish that a session expired.

On `PLATFORM_BLOCKED`, `RATE_LIMITED`, `NEED_LOGIN` or `BUSY`, stop the attempt and follow the relevant hint. Avoid repeated retries or opening extra windows. If a tool appears outdated, record the error and version and offer one update. Leave upstream installation files intact.
