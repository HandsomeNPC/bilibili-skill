# QR Login Architecture, Cross-Process Session Recovery & QQ Media Delivery

## Problem

The skill's CLI (`python3 main.py <module> <action>`) spawns a **new Python process per invocation**. The QR login flow requires two steps:

1. `qr_start` — generates a QR code and stores the `QrCodeLogin` object in memory (`_qr_sessions` dict)
2. `qr_wait` / `qr_poll` — uses that same `QrCodeLogin` object to poll for scan status

In the original code, `_qr_sessions` was an in-memory dict on `LoginManager`. When `qr_start` ran in one CLI call and `qr_wait` in a separate call, the session was lost — `qr_wait` returned `"Unknown session_id"`.

This was especially problematic for Hermes, which needs to:
- Run `qr_start` → get QR image path → send image to user via MEDIA:
- Then run `qr_wait` in a separate call (or background process) while waiting for user to scan

## Solution: Pickle-based Session Persistence

### Changes to `login_manager.py`

1. **`qr_start` now persists the session to disk**:
   ```python
   session_file = Path(tempfile.gettempdir()) / f"bili_qr_session_{session_id}.json"
   with open(session_file, "wb") as f:
       pickle.dump(entry["qr"], f)
   ```

2. **`qr_poll` / `qr_wait` recover from disk if not in memory**:
   ```python
   def _recover_session(self, session_id: str):
       session_file = Path(tempfile.gettempdir()) / f"bili_qr_session_{session_id}.json"
       if session_file.exists():
           with open(session_file, "rb") as f:
               qr_obj = pickle.load(f)
           self._qr_sessions[session_id] = {"qr": qr_obj, "png_path": ...}
   ```

3. **`_cleanup_qr_session` removes both memory and disk**:
   Deletes the pickle file and in-memory dict entry.

4. **Login success auto-saves credentials to default file**:
   ```python
   def _save_credentials_to_default_file(self, credential):
       default_path = Path.home() / ".hermes" / "bilibili-credentials.json"
       # Writes sessdata, bili_jct, buvid3, dedeuserid, ac_time_value with 0600 perms
   ```
   Called from `_maybe_credential()` when `qr_poll` detects `QrCodeLoginEvents.DONE`.

### Changes to `main.py`

1. **CLI auto-loads `~/.hermes/bilibili-credentials.json`**:
   ```python
   default_cred = Path.home() / ".hermes" / "bilibili-credentials.json"
   if default_cred.exists():
       kwargs["credential_file"] = str(default_cred)
   ```
   This means CLI calls no longer need `--credential-file` or env vars if the default file exists.

2. **Added `import os`** at the top.

## Pitfalls Discovered

### Pitfall 1: QR codes expire in ~180 seconds
Bilibili QR codes have a ~3-minute TTL. If the user doesn't scan within that window, `qr_wait` returns `state: "expired"`. The agent should inform the user and re-run `qr_start` to generate a fresh code.

### Pitfall 2: BV13C9xBtEuf returns "稿件不可见" (code 62002)
This specific video returns an error not because of a skill bug, but because the video itself is deleted or under review. Agent should not treat this as a skill failure.

### Pitfall 3: `login verify` returns limited info
`verify` returns `uid` but `username`, `vip_type`, and `level` are often `null`. This is a bilibili-api-python limitation, not a bug.

### Pitfall 4: Sending images to QQ users — use MEDIA: tags, NOT send_message

When the agent needs to send a QR code image to a QQ user, the **only correct method** is to include a `MEDIA:<local_path>` tag in the agent's response text. The Hermes gateway has a built-in `extract_media()` method in `base.py` that scans for these tags, and the QQ adapter implements rich media delivery via QQ's official `/v2/users/{openid}/files` upload endpoint + `MSG_TYPE_MEDIA` message type.

**DO NOT use the `send_message` tool** to send images — this tool only goes through the text message channel and QQ cannot display images sent that way. The user explicitly corrected this: "我的QQ没法接受图片，你是不是应该用官方开放平台的富媒体消息接口实现".

Key files in Hermes gateway (existing, not modified):
- `gateway/platforms/base.py` — `extract_media()` scans response text for `MEDIA:` tags
- `gateway/run.py` — `_deliver_media_post_stream()` calls `send_image_file()` for extracted media
- `gateway/platforms/qqbot/adapter.py` — `send_image_file()` → `_upload_media()` → `_send_media()` uses QQ official rich media API

Example: In the agent's reply text, write:
```
请用B站APP扫描二维码登录：
MEDIA:/tmp/bili_qr_a01003b1be334c41a08c61d3b3a6196b.png
```
The gateway will automatically extract the path, upload it to QQ, and send it as a native image.

### Pitfall 5: `url` parameter naming — watcher, subtitle, player use `url`, not `bvid`/`aid`

Several modules (👀 watcher, 📝 subtitle, ▶️ player, ⬇️ downloader) accept video identifiers via a single `url` parameter. This `url` field accepts BV IDs (e.g. `"BV1xx411c7mD"`), AV IDs, or full bilibili.com URLs — the internal `utils.py` resolver handles all formats.

**Common mistake**: passing `{"bvid": "BV1xx..."}` or `{"aid": 12345}` instead of `{"url": "BV1xx..."}` causes a `TypeError: missing 1 required positional argument: 'url'` crash. Always use `url` for these modules.

Modules that DO use `bvid` directly: 🔥 hot_monitor (returns bvid in results), 💬 comment_ops (accepts `oid` + `type` or `url`), 📨 message_ops (uses `receiver_id`, `talker_id`). Check each module's parameter table in SKILL.md before constructing CLI calls.

Quick reference:
| Module | Video ID param | Example |
|---|---|---|
| watcher | `url` | `{"url": "BV1xx411c7mD"}` |
| subtitle | `url` | `{"url": "BV1xx411c7mD"}` |
| player | `url` | `{"url": "BV1xx411c7mD"}` |
| downloader | `url` | `{"url": "BV1xx411c7mD"}` |
| comment_ops | `url` or `oid`+`type` | `{"url": "BV1xx411c7mD"}` or `{"oid": 12345, "type": 1}` |
| video_manager | `url` | `{"url": "BV1xx411c7mD"}` |

### Pitfall 6: Temp files accumulate
QR PNG files are saved to `/tmp/bili_qr_<session_id>.png` and session pickles to `/tmp/bili_qr_session_<session_id>.json`. The `qr_start` method sweeps stale QR PNGs from previous runs, but session pickles are only cleaned on successful login or explicit cleanup. A reboot or periodic `/tmp` cleanup handles this naturally.

## Credential File Location

- **Primary**: `~/.hermes/bilibili-credentials.json` (0600 permissions)
- **Skill-local fallback**: `.credentials.json` in the skill directory (only used when `persist=True` is explicitly set)
- The CLI prioritizes the primary location. If it exists, all CLI calls automatically use it.

## File Change Summary

| File | Changes |
|---|---|
| `SKILL.md` | name → `bilibili-skills`; added 🔐 auto-login flow section with 4 steps |
| `src/login_manager.py` | pickle session persistence, `_recover_session()`, `_save_credentials_to_default_file()`, cleanup of disk files |
| `main.py` | `import os`; CLI auto-loads `~/.hermes/bilibili-credentials.json` when it exists |