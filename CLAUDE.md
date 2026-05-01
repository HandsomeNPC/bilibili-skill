# CLAUDE.md

This file provides guidance to Claude (claude.ai/code) when working with code in this repository.

## Project Overview

`bilibili-all-in-one` is a Python skill that packages eleven Bilibili capabilities behind one unified async interface:

- **Public / read-only**: hot monitor, downloader, watcher, subtitle, player
- **Write / authenticated**: publisher, video manager, comment ops, message ops, data ops
- **Auth bootstrap**: login manager (QR / password / SMS)

It is consumable as an AI Agent skill (declared in `skill.json` / `SKILL.md`), a CLI, and a Python library. Runtime: **Python >= 3.9** (required by `bilibili-api-python`). `ffmpeg` is an optional external dependency used to merge DASH video/audio streams.

**Core dependency**: all Bilibili API calls are delegated to [`bilibili-api-python`](https://github.com/Nemo2011/bilibili-api) (GPL-3.0, installed via pip). This project's own source is MIT. There is NO hand-rolled HTTP layer — do not reintroduce one.

## Commands

### Install
```bash
pip install -r requirements.txt
# Optional, only for the speech-recognition fallback in the subtitle module:
pip install faster-whisper
```

### CLI invocation
The project has a single entry point. All modules go through it:
```bash
python main.py <skill_name> <action> '<params_json>'
```
Examples:
```bash
python main.py hot_monitor get_hot '{"page_size": 5}'
python main.py login qr_start '{"channel": "web"}'
python main.py video_manager list_my_uploads '{"status": "pubed"}'
python main.py comment_ops list '{"url": "BV1xx411c7mD"}'
python main.py message_ops list_sessions '{"session_type": "dm"}'
python main.py data_ops overview '{"period": "week"}'
```
`skill_name` accepts the canonical name, the `bilibili_*` prefix variant, and short aliases (e.g. `hot_monitor`, `bilibili_hot_monitor`, `hot`; `login`, `bilibili_login`; `dm` for `message_ops`; `analytics` for `data_ops`). See `skill_map` in `main.py`.

### Tests / lint
There is **no test suite, no linter config, and no build step** in this repo. `STRUCTURE.md` references a `tests/` directory but it does not currently exist on disk — do not assume one is present. If you add tests, also update `STRUCTURE.md` and `skill.json`'s `files` list.

### Quick smoke check
Validate that the package imports and the dispatcher resolves a no-auth action:
```bash
python -c "import asyncio; from main import BilibiliAllInOne; print(asyncio.run(BilibiliAllInOne().execute('hot_monitor', 'get_hot', page_size=1)))"
```

## Architecture

### Two-layer dispatch
1. **`main.py :: BilibiliAllInOne`** is a thin façade that constructs a single shared `BilibiliAuth` and instantiates the eleven module classes with it. It exposes `async execute(skill_name, action, **kwargs)` that resolves `skill_name` via `skill_map` and forwards the call.
2. **Each module class** (in `src/<module>.py`) implements its own `async execute(action, **kwargs)` method that uses `inspect.signature` to filter kwargs and dispatches to per-action coroutines. Adding a new action = add a method on the module class **and** a branch in that module's `execute`. Adding a new module = create the class, register it in `BilibiliAllInOne.__init__`, and add aliases to `skill_map`.

All actions return a dict shaped `{"success": True, ...}` or `{"success": False, "message": "..."}`. Preserve this contract. Errors from `bilibili-api-python` (e.g. `ResponseCodeException`, `CredentialNoSessdataException`) must be caught inside the action method and converted to `success: False` — never leak raw exceptions to the caller.

### `BilibiliAuth` is a `Credential` factory
`src/auth.py :: BilibiliAuth` is the single source of truth for credentials. It is **not** an HTTP client anymore — it holds five fields (`sessdata`, `bili_jct`, `buvid3`, `dedeuserid`, `ac_time_value`) and produces a fresh `bilibili_api.Credential` on every call via `to_credential()`. New modules do:
```python
def _cred(self):
    return self.auth.to_credential() if self.auth else None
```
and pass that into bilibili-api calls. **Do not cache the Credential** — the login flow may mutate `BilibiliAuth` mid-process, and a fresh instance reflects the latest state.

After a successful login, `LoginManager` calls `auth.update_from_credential(cred)` which writes the new fields back AND (if `persist` is on) saves to `.credentials.json`. This is how every other module immediately sees the new session.

Credential resolution order (at construction time):
1. Explicit constructor params
2. Explicit `credential_file` (JSON)
3. Persisted `.credentials.json` (only when `persist=True` or `BILIBILI_PERSIST=1`)
4. Environment variables: `BILIBILI_SESSDATA` / `BILIBILI_BILI_JCT` / `BILIBILI_BUVID3` / `BILIBILI_DEDEUSERID` / `BILIBILI_AC_TIME_VALUE`

`save_to_file()` writes with `0o600` permissions via `os.open` + `os.fdopen` — keep that ownership-handover pattern intact (the `try/except` in `save_to_file` exists specifically because `os.fdopen` takes ownership of the fd on success but not on failure).

**Auth semantics**:
- `is_authenticated` — requires just `sessdata` (read-most endpoints)
- `has_csrf` — requires `sessdata` AND `bili_jct` (write endpoints)

Write-capable modules (`video_manager`, `comment_ops.send/like/...`, `message_ops.send`, `publisher`) check `has_csrf` before acting and return a structured error if missing. Read endpoints only check `is_authenticated`.

### Module responsibilities
- `hot_monitor` → `bilibili_api.hot` + `bilibili_api.rank`
- `watcher` → `bilibili_api.video.Video` (info, detail, stat, online)
- `player` → `Video.get_download_url` + `Video.get_danmakus` + `Video.get_pages`
- `downloader` → `Video.get_download_url` then streams bytes via raw `httpx` (bilibili-api doesn't expose a stream-to-disk helper; Referer header is mandatory, see `DEFAULT_HEADERS` in `utils.py`)
- `subtitle` → `Video.get_subtitle` + in-process srt/ass/vtt/txt/json formatting + optional whisper/danmaku fallback
- `publisher` → `bilibili_api.video_uploader.VideoUploader` + `VideoMeta` + `upload_cover`
- `login_manager` → `bilibili_api.login_v2` (QR `QrCodeLogin`, `login_with_password`, `send_sms` / `login_with_sms`)
- `video_manager` → `Video.like/pay_coin/triple/set_favorite/add_tag/delete_tag` + `creative_center.get_video_upload_manager_info` + `favorite_list`
- `comment_ops` → `bilibili_api.comment` (`get_comments`, `send_comment`, `Comment.like/hate/pin/delete/report/get_sub_comments`) + `creative_center.get_comments/del_comments` for the creator panel
- `message_ops` → `bilibili_api.session` (`get_sessions`, `fetch_session_msgs`, `send_msg`, `get_unread_messages`, `get_replies/at/likes`). Do NOT expose `Session.run()` long-poll listener as a skill action — it's incompatible with one-shot request/response.
- `data_ops` → `bilibili_api.creative_center` (overview / graph / fan / video / article variants)

### Cross-module composition
`SubtitleDownloader` is special: it receives the existing `downloader` and `player` instances (not just `auth`) so its fallback path can reuse audio downloads and danmaku fetching:
```
CC subtitle missing → faster-whisper transcription on downloaded audio
                    + danmaku-as-SRT export
```
Both fallbacks are returned together under `result["transcription"]` and `result["danmaku"]`. `faster-whisper` is imported lazily inside the fallback so it stays an optional dependency.

`BilibiliPublisher` is lazy-initialized via the `publisher` `@property` on `BilibiliAllInOne` because its `__init__` hard-raises `ValueError` when credentials are absent. All other auth-required modules (`video_manager`, `comment_ops`, `message_ops`, `data_ops`, `login`) are constructed eagerly and validate auth per-action, returning structured errors rather than raising.

### `src/utils.py` is for helpers only
**There are no API URL constants or HTTP primitives here anymore.** Modules must call `bilibili-api-python` directly. Helpers that remain:
- `QUALITY_MAP` — string → Bilibili `qn` integer (used by downloader/player for human-friendly quality picks)
- `CATEGORY_TID` — string → tid integer (used by hot_monitor)
- `DEFAULT_HEADERS` — Referer/Origin headers used only by the downloader's raw `httpx` stream (bilibili-api supplies its own headers otherwise)
- `extract_bvid` / `extract_aid` / `parse_video_url` — URL/BV/av parsers
- `resolve_video(url_or_bvid, credential=None)` — returns a ready `bilibili_api.video.Video` instance; **every action that takes `url` should use this** rather than instantiating `Video` directly
- `resolve_oid_and_type(url_or_id, resource_type)` — for comment ops, converts a video URL or raw numeric oid + resource_type string into `(oid, CommentResourceType)`
- `sanitize_filename` — cross-platform-safe filename transform
- `format_duration`, `format_number`, `ensure_dir`

`generate_wbi_sign` is a deprecated stub that raises `NotImplementedError` — WBI signing is now handled inside bilibili-api. Do not reintroduce a hand-rolled signer.

### Login flow specifics
`LoginManager` keeps QR sessions in-process (`_qr_sessions: Dict[str, {"login": QrCodeLogin, "png_path": str}]`) keyed by a `uuid4`. Lifecycle:
1. `qr_start` → writes PNG to `tempfile.gettempdir()/bili_qr_<session_id>.png`, returns base64 + path + terminal string. Also runs `_reap_stale_qr_pngs()` to clean PNGs older than 30 minutes left behind by killed previous processes (covers Linux `/tmp` retention up to 10 days).
2. `qr_poll` → single state check. On `DONE`, calls `auth.update_from_credential(cred)` AND `_cleanup_qr_session(session_id)` (deletes PNG). On `TIMEOUT`, same cleanup.
3. `qr_wait` → async loop over `qr_poll` with `max_wait` / `interval`.
4. `logout` → drops all pending QR sessions (removes their PNGs) then `auth.clear()`.

Geetest-gated flows (`password_login`, `sms_send`) require the caller to supply a pre-solved Geetest 4-tuple (`gt`, `challenge`, `validate`, `seccode`). Do NOT attempt to solve Geetest in-process. Recommended default for automation is QR login.

### Network surface (whitelisted)
All HTTP traffic (via bilibili-api) targets:
`api.bilibili.com`, `member.bilibili.com`, `passport.bilibili.com`, `api.vc.bilibili.com`, `message.bilibili.com`, `upos-sz-upcdnbda2.bilivideo.com`, `www.bilibili.com`, `i0.hdslb.com`, `i.hdslb.com`, `data.bilibili.com`.

This is asserted in both `skill.json` (`permissions.network.allowed_domains`) and `SKILL.md`. Do not introduce third-party telemetry, analytics, or proxy hosts.

### Skill manifest coupling
`skill.json` declares the public action surface (each skill's `parameters.action` enum) and the `files` list. When you add/remove actions or modules, update **all four** of:
- `main.py` (`skill_map`, `BilibiliAllInOne.__init__`)
- The owning module's `execute` dispatch
- `skill.json` (`skills[].parameters` and `files`)
- `SKILL.md` and `README.md` action tables

These are the contract between the skill runtime and the code; they drift easily.

## Conventions specific to this repo

- **Async everywhere.** Every module method that touches the network is `async`; the CLI entry uses `asyncio.run`. Don't introduce sync HTTP calls inside module methods.
- **Lazy imports of bilibili-api.** Inside each action method, `from bilibili_api import ...` is done lazily so that import-time costs don't hit modules that are never exercised. Keep this pattern — module-level imports of `bilibili_api.video` etc. will slow startup noticeably.
- **No direct `Credential` construction in modules.** Always go through `self.auth.to_credential()` so the login module's writeback path works.
- **No auto credential persistence.** Default behavior keeps credentials in memory only. Persistence is opt-in via `persist=True` or `BILIBILI_PERSIST=1` and writes to `.credentials.json` (gitignored, `0600`).
- **Documentation language.** `README.md` is Chinese, `SKILL.md` is English; keep both in sync when changing user-visible behavior.
- **`.venv/` and `plan-*.md` are gitignored.** Do not commit virtual-env or planning-doc churn.
- **License boundary.** Project code is MIT. `bilibili-api-python` runtime dependency is GPL-3.0 — installed via pip, not vendored. `SKILL.md` and `skill.json` surface this; preserve those notices.
