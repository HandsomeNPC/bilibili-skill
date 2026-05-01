# CLAUDE.md

This file provides guidance to Claude (claude.ai/code) when working with code in this repository.

## Project Overview

`bilibili-all-in-one` is a Python skill packaging six Bilibili capabilities (hot monitor, downloader, watcher, subtitle, player, publisher) behind one unified async interface. It is consumable as an AI Agent skill (declared in `skill.json` / `SKILL.md`), a CLI, and a Python library. Runtime: Python >= 3.8; `ffmpeg` is an optional external dependency used to merge DASH video/audio streams.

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
python main.py downloader get_info '{"url": "BV1xx411c7mD"}'
python main.py subtitle download '{"url": "BV1xx411c7mD", "language": "zh-CN", "format": "srt"}'
```
`skill_name` accepts the canonical name, the `bilibili_*` prefix variant, and short aliases (e.g. `hot_monitor`, `bilibili_hot_monitor`, `hot`). See the `skill_map` in `main.py`.

### Tests / lint
There is **no test suite, no linter config, and no build step** in this repo. `STRUCTURE.md` references a `tests/` directory but it does not currently exist on disk — do not assume one is present. If you add tests, also update `STRUCTURE.md` and `skill.json`'s `files` list.

### Quick smoke check
Validate that the package imports and the dispatcher resolves a no-auth action:
```bash
python -c "import asyncio; from main import BilibiliAllInOne; print(asyncio.run(BilibiliAllInOne().execute('hot_monitor', 'get_hot', page_size=1)))"
```

## Architecture

### Two-layer dispatch
1. **`main.py :: BilibiliAllInOne`** is a thin façade that constructs a single shared `BilibiliAuth` and instantiates the six module classes with it. It exposes `async execute(skill_name, action, **kwargs)` that resolves `skill_name` via `skill_map` and forwards the call.
2. **Each module class** (in `src/<module>.py`) implements its own `async execute(action, **kwargs)` method that dispatches to per-action coroutines. So adding a new action = add a method on the module class **and** a branch in that module's `execute`. Adding a new module = create the class, register it in `BilibiliAllInOne.__init__`, and add aliases to `skill_map`.

All actions return a dict shaped `{"success": True, ...}` or `{"success": False, "message": "..."}`. Preserve this contract.

### Shared state via `BilibiliAuth`
`src/auth.py :: BilibiliAuth` is the single source of truth for credentials and HTTP clients. Every module receives the same instance and calls `self.auth.get_client()` (or builds an unauthenticated `httpx.AsyncClient` with `DEFAULT_HEADERS` when `auth` is `None`, see `HotMonitor._get_client` for the pattern). Credential resolution order is:
1. Explicit constructor params (`sessdata`, `bili_jct`, `buvid3`)
2. Explicit `credential_file` (JSON)
3. Persisted `.credentials.json` (only when `persist=True` or `BILIBILI_PERSIST=1`)
4. Environment variables `BILIBILI_SESSDATA` / `BILIBILI_BILI_JCT` / `BILIBILI_BUVID3`

`save_to_file()` writes with `0o600` permissions via `os.open` + `os.fdopen` — keep that ownership-handover pattern intact (the `try/except` in `save_to_file` exists specifically because `os.fdopen` takes ownership of the fd on success but not on failure).

`is_authenticated` requires both `sessdata` and `bili_jct`. `bili_jct` is the CSRF token used by write APIs (`publisher`).

### Cross-module composition
`SubtitleDownloader` is special: it receives the existing `downloader` and `player` instances (not just `auth`) so its fallback path can reuse audio downloads and danmaku fetching:
```
CC subtitle missing → faster-whisper transcription on downloaded audio
                    + danmaku-as-SRT export
```
Both fallbacks are returned together under `result["transcription"]` and `result["danmaku"]`. `faster-whisper` is imported lazily inside the fallback so it stays an optional dependency.

`BilibiliPublisher` is lazy-initialized via the `publisher` `@property` on `BilibiliAllInOne` because it requires authentication and shouldn't be constructed for read-only workflows.

### `src/utils.py` is the central registry
- All Bilibili API endpoints (`API_BASE`, `API_HOT`, `API_PLAY_URL`, …) live here — modules must import from `utils`, not hardcode URLs.
- `QUALITY_MAP` (string → Bilibili `qn` integer) and `CATEGORY_TID` (string → tid integer) are the authoritative mappings used across `downloader`, `player`, and `hot_monitor`.
- `extract_bvid` / `extract_aid` / `parse_video_url` accept either a URL or a bare BV/AV id — every action that takes `url` should run input through these.
- `generate_wbi_sign` implements Bilibili's WBI signature (mixin-key permutation + md5). When adding endpoints that require WBI auth, reuse this function rather than reimplementing the encoding table.
- `sanitize_filename` is what enforces cross-platform safe output names — call it before writing any file derived from a video title.

### Network surface (whitelisted)
All HTTP traffic must go to: `api.bilibili.com`, `member.bilibili.com`, `upos-sz-upcdnbda2.bilivideo.com`, `www.bilibili.com`. This is asserted in both `skill.json` (`permissions.network.allowed_domains`) and `SKILL.md`. Do not introduce third-party telemetry, analytics, or proxy hosts.

### Skill manifest coupling
`skill.json` declares the public action surface (each skill's `parameters.action` enum) and the `files` list. When you add/remove actions or modules, update:
- `main.py` (`skill_map`, `BilibiliAllInOne.__init__`)
- The owning module's `execute` dispatch
- `skill.json` (`skills[].parameters` and `files`)
- `SKILL.md` and `README.md` action tables

These four locations are the contract between the skill runtime and the code; they drift easily.

## Conventions specific to this repo

- **Async everywhere.** Every module method that touches the network is `async`; the CLI entry uses `asyncio.run`. Don't introduce sync HTTP calls inside module methods.
- **HTTP client lifecycle.** Use `async with self.auth.get_client() as client:` (or the `_get_client` pattern from `HotMonitor`) per call. Don't keep long-lived clients on instances.
- **Headers.** Bilibili rejects requests without a sane `Referer`/`Origin`; always go through `DEFAULT_HEADERS` in `utils.py` (already applied by `BilibiliAuth.get_headers`).
- **No auto credential persistence.** Default behavior keeps credentials in memory only. Persistence is opt-in via `persist=True` or `BILIBILI_PERSIST=1` and writes to `.credentials.json` (gitignored, `0600`).
- **Documentation language.** `README.md` is Chinese, `SKILL.md` is English; keep both in sync when changing user-visible behavior.
