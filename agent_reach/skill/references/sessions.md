# Sessions and the dedicated browser

Read this guide when a user wants to sign in, sign out, switch accounts or resolve `NEED_LOGIN`.

## What runs locally

Browser channels share one dedicated profile, separate from the user's everyday Chrome profile. Adding a browser channel prepares the required tools and extension. If CloakBrowser cannot be installed, an installed copy of Chrome can run the dedicated profile. Windows may require the user to confirm installation of the extension. To retry the original download, use `agent-reach browser setup --retry-cloak`.

Queries normally run headlessly. During a visible sign-in session, wait for the user to confirm completion. Leave their window open. The browser saves progress periodically, closes after ten idle minutes and reopens on demand. Calls and user interaction reset the idle timer.

Up to two queries per site and four overall can run at once. Additional queries wait for up to two minutes before returning `BUSY`. Searches on one platform start at least ten seconds apart. Sign-in, logout and browser setup wait for active queries.

## Which account is used

- On first use, a browser channel can copy the requested site's cookies from a local Chrome profile connected through the OpenCLI extension. The source remains unchanged. This may select the user's main account. Check that the user wants that account before using it.
- Reuse is site-specific. The dedicated browser keeps the saved session and does not periodically reimport cookies. If no source is connected, it can still use a previously saved session. Only a successful action confirms access.
- `agent-reach browser profiles` lists connected profiles. Use `agent-reach browser use <ID>` to choose one with the user's agreement.
- `agent-reach login <channel> --import-existing` requests a fresh site-specific copy. A missing bridge or unavailable session can produce `NEED_SETUP`. Keep the existing session in place.
- Manual sign-in, logout or channel removal prevents automatic reimport for that site.

## When sign-in is necessary

1. Keep useful public results. Ask for sign-in only when a necessary action returns `NEED_LOGIN`. A login button on an otherwise readable page is insufficient evidence.
2. Run `agent-reach login <channel>` for the requested site. The user completes authentication in the browser or a channel's interactive tool. Never ask for passwords, tokens or cookie values.
3. Follow the returned `next` instructions. Xueqiu can require `agent-reach login xueqiu --sync` after the user signs in. Bilibili uses its saved login for subtitles. An upstream job detail failure on BOSS Zhipin need not mean the session expired.
4. Retry the original action once after the user confirms completion. Stop on platform verification or rate limiting.

## Sign out or remove a channel

`agent-reach logout <channel>` clears that site's managed session. `agent-reach remove <channel>` also removes the channel and private tools no other channel needs. Other sites are preserved. If cleanup fails, the channel record stays in place so the user can resolve the error and retry.
