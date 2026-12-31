# What each channel can return

Start with public search or a public page when that meets the request. Use `agent-reach channels <channel> --text` for current commands. The table describes possible results. To see which actions have passed on this machine, check `verified_actions` in `agent-reach doctor`. A successful install or saved session says nothing about a particular request.

| Channel | Public sources may provide | Channel actions and limits |
| --- | --- | --- |
| European data portal (`eu`) | Dataset descriptions, publishers and formats on [data.europa.eu](https://data.europa.eu/) | `search` filters by catalogue country. `read` accepts a dataset ID or link. Check the language and machine translation fields in `raw`. Neither action downloads dataset files. |
| GitHub | Public repositories, README files, issues and pull requests | `search` finds repositories. `read` includes the README when available or up to 50 issue or pull request comments. Private content depends on permissions. |
| YouTube | Titles, descriptions and available captions | `search`, `read`, `subtitle`, `transcribe`. Only report captions when you have their text. Transcription uses a configured provider. There is no comments action. |
| Bilibili | Search results, video descriptions and statistics | `search`, `read`, `hot`, `subtitle`. Subtitles cover the first part of a video and may require sign-in. There is no comments action. |
| Reddit | Posts and some comments | `search`, `read`, `subreddit`. Site access can require sign-in. Report only returned comments and replies. |
| X / Twitter | Indexed posts and some embedded text | `search`, `profile`, `tweets`, `thread`. A readable post may have replies that were unavailable. |
| Xiaohongshu | Indexed note IDs, authors and titles | `search`, `read`, `comments`. Descriptions, loaded comments and replies only. Leave missing fields empty. |
| Instagram | Profile snippets | `search` finds users. `profile` and `posts` return available profile information and recent post descriptions. Images, video and comment threads need separate evidence. |
| Facebook | Search snippets and page summaries | `search`, `profile`. Summaries can be truncated. There is no post detail or comments action. |
| LinkedIn | Indexed jobs and public job descriptions | `jobs`, `read`. Use a full job link. Site search may require sign-in. |
| BOSS Zhipin | Job titles, links and summaries | `search`, `read`. If a salary is encoded, check the job detail. Never infer the digits. |
| V2EX | Topics, bodies and public replies | `hot`, `node`, `read`, `user`. Check pagination and counts before claiming all replies were read. |
| Xueqiu | Stock names, codes and quotes | `quote`, `search`, `hot_posts`, `hot_stocks`. Verify community access separately from quotes. |
| Web | Search results and page text | `search` uses Exa. `read` uses Jina or Exa. A snippet, empty page or verification screen does not establish that the article was read. |
| Xiaoyuzhou | Episode title and description | `transcribe` sends audio to Groq. Configure a key with `agent-reach configure groq-key`. |

If a user declines sign-in, share the public results you already have. A sign-in may make a particular action available. It cannot guarantee that a thread, transcript or feed is complete.
