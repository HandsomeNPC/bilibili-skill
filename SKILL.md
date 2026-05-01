---
name: bilibili-all-in-one
description: >
  A comprehensive Bilibili toolkit built on bilibili-api-python that
  integrates hot trending monitoring, video downloading, video watching
  / playback, subtitle downloading, and video publishing, PLUS login,
  own-video management, comment operations, private messaging, and
  creator-center data analytics — all behind a single unified interface.
  Supports Bilibili session cookie authentication; read-only public
  endpoints work without credentials.
version: 2.0.0
type: code
implementation: python
interface: cli-and-api
runtime: python>=3.9
languages:
  - zh-CN
  - en
tags:
  - bilibili
  - video-download
  - hot-trending
  - subtitle
  - danmaku
  - video-publish
  - video-player
  - login
  - video-management
  - comment-ops
  - message-ops
  - creator-analytics
  - batch-download
  - multi-format
author: wscats
license: MIT
homepage: https://github.com/wscats/bilibili-all-in-one
repository: https://github.com/wscats/bilibili-all-in-one
entry_point: main.py
required_env_vars: []
optional_env_vars:
  - BILIBILI_SESSDATA
  - BILIBILI_BILI_JCT
  - BILIBILI_BUVID3
  - BILIBILI_DEDEUSERID
  - BILIBILI_AC_TIME_VALUE
  - BILIBILI_PERSIST
install: pip install -r requirements.txt
---

# Bilibili All-in-One Skill

A comprehensive Bilibili toolkit that integrates hot trending monitoring, video downloading, video watching/playback, subtitle downloading, video publishing, login, own-video management, comment operations, private messaging, and creator-center data analytics into a single unified skill.

> **⚠️ Optional Environment Variables:** `BILIBILI_SESSDATA`, `BILIBILI_BILI_JCT`, `BILIBILI_BUVID3`, `BILIBILI_DEDEUSERID`, `BILIBILI_AC_TIME_VALUE`, `BILIBILI_PERSIST`
> These are sensitive Bilibili session cookies needed for authenticated operations (publishing, comments, likes, DMs, creator analytics, etc.).
> **Read-only public endpoints work WITHOUT credentials:** hot monitoring, standard-quality downloads, subtitle listing, danmaku, stats viewing.
>
> **📦 Install:** `pip install -r requirements.txt` (depends on `bilibili-api-python`, `httpx`, `qrcode`, `Pillow`)
>
> **📚 Powered by** [`bilibili-api-python`](https://github.com/Nemo2011/bilibili-api) — all network calls delegate to this library. The library is GPL-3.0; this skill's own source remains MIT.
>
> **🔗 Source:** [github.com/wscats/bilibili-all-in-one](https://github.com/wscats/bilibili-all-in-one)

---
### 何时激活

当用户**明确请求**以下 Bilibili 相关操作时，本 Skill 可被激活：

| 触发场景 | 匹配的模块 | 典型触发词 |
|---|---|---|
| 查看B站热门、热搜、排行榜、必看榜 | 🔥 Hot Monitor | "热门"、"热搜"、"排行"、"趋势"、"必看"、"流行"、"榜单" |
| 下载B站视频、提取音频、批量下载 | ⬇️ Downloader | "下载"、"保存视频"、"提取音频"、"导出MP4"、"批量下载" |
| 查看视频播放量、点赞数、数据追踪、对比 | 👀 Watcher | "播放量"、"点赞"、"数据"、"统计"、"对比"、"监控"、"追踪"、"观看量" |
| 下载字幕、转换字幕格式、合并字幕 | 📝 Subtitle | "字幕"、"CC"、"SRT"、"ASS"、"字幕下载"、"字幕转换"、"翻译" |
| 播放视频、获取弹幕、播放列表 | ▶️ Player | "播放"、"弹幕"、"播放地址"、"分P"、"播放列表"、"danmaku" |
| 上传视频、发布、定时发布、草稿、编辑 | 📤 Publisher | "上传"、"发布"、"投稿"、"定时发布"、"草稿"、"编辑视频" |
| 扫码登录、账号登录、短信登录、退出登录 | 🔐 Login | "登录"、"扫码"、"二维码"、"账号登录"、"短信登录"、"退出" |
| 管理自己的稿件、草稿、收藏夹、点赞投币三连 | 🎬 Video Manager | "我的视频"、"草稿"、"收藏夹"、"点赞"、"投币"、"三连"、"收藏" |
| 发评论、回复、置顶、删评、评论管理 | 💬 Comment Ops | "评论"、"回复"、"置顶"、"删评"、"评论管理" |
| 发私信、看会话、未读、@通知、点赞通知 | 📨 Message Ops | "私信"、"DM"、"消息"、"@"、"通知"、"未读" |
| 创作中心数据、播放/粉丝走势、完播率、播放来源 | 📊 Data Ops | "数据"、"创作中心"、"粉丝增长"、"完播率"、"看板"、"数据分析" |

> ⚠️ **注意**：本 Skill 不会仅因消息中出现 Bilibili 链接或 BV 号就自动激活。只有当用户明确表达了操作意图时才会被调用。涉及写操作（发布/评论/点赞/私信/编辑等）时，需要用户提供凭证。

---

## Features
| Module | Description |
|---|---|
| 🔥 **Hot Monitor** | Monitor Bilibili hot/trending videos and topics in real-time |
| ⬇️ **Downloader** | Download Bilibili videos with multiple quality and format options |
| 👀 **Watcher** | Watch and track video engagement metrics |
| 📝 **Subtitle** | Download and process subtitles in multiple formats and languages |
| ▶️ **Player** | Get playback URLs, danmaku (bullet comments), and playlist info |
| 📤 **Publisher** | Upload, schedule, edit, and manage videos on Bilibili |
| 🔐 **Login** | QR code, password, and SMS login flows (poll-based, non-interactive safe) |
| 🎬 **Video Manager** | Manage own uploads / drafts / favorite folders, like / coin / triple / favorite / tag |
| 💬 **Comment Ops** | List, send, reply, like, hate, pin, delete, report comments; creator comment management |
| 📨 **Message Ops** | Private messages, conversations, unread counts, @ / reply / like notifications |
| 📊 **Data Ops** | Creator-center analytics: overview / graph / fan stats / completion rate / source breakdown |

## Installation

### Requirements

- Python >= 3.9 (required by `bilibili-api-python`)
- ffmpeg (optional, for merging DASH video/audio into mp4 when downloading)

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Dependencies

- `bilibili-api-python >= 17.0.0`
- `httpx >= 0.24.0`
- `qrcode >= 7.4.0`
- `Pillow >= 10.0.0`
- `faster-whisper >= 1.0.0` *(optional, for the speech-recognition subtitle fallback)*

## Configuration

Authenticated features (publishing, commenting, DMs, analytics, own-video management, etc.) require Bilibili credentials. Three ways to provide them:

### 1. Environment Variables

```bash
export BILIBILI_SESSDATA="your_sessdata"
export BILIBILI_BILI_JCT="your_bili_jct"
export BILIBILI_BUVID3="your_buvid3"
export BILIBILI_DEDEUSERID="your_uid"         # optional, speeds up DM send
export BILIBILI_AC_TIME_VALUE="your_refresh"  # optional, for auto-refresh
```

### 2. Credential File

Create a JSON file (e.g., `credentials.json`):

```json
{
  "sessdata": "your_sessdata",
  "bili_jct": "your_bili_jct",
  "buvid3": "your_buvid3",
  "dedeuserid": "your_uid",
  "ac_time_value": "your_refresh_token"
}
```

### 3. Direct Parameters

Pass credentials directly when initializing:

```python
from main import BilibiliAllInOne

app = BilibiliAllInOne(
    sessdata="your_sessdata",
    bili_jct="your_bili_jct",
    buvid3="your_buvid3",
    dedeuserid="your_uid",
)
```

### 4. Persistent Storage (Optional)

By default, credentials are kept **in-memory only** and are not saved to disk. To enable persistence:

```bash
export BILIBILI_PERSIST=1
```

```python
app = BilibiliAllInOne(persist=True)
```

When persistence is enabled, credentials are auto-saved to `.credentials.json` (0600 permissions) and auto-loaded on next startup. You can also call `auth.clear_persisted()` to delete the file.

> **How to get cookies:** Log in to [bilibili.com](https://www.bilibili.com), open DevTools → Application → Cookies, and copy the values of `SESSDATA`, `bili_jct`, `buvid3`, `DedeUserID`. Alternatively, use this skill's `bilibili_login qr_start` + `qr_wait` actions.

## ⚠️ Security & Privacy

### Credential Handling

This skill handles **sensitive Bilibili session cookies**:

| Concern | Detail |
|---|---|
| **What credentials are needed?** | `SESSDATA`, `bili_jct`, `buvid3`, `DedeUserID`, `ac_time_value` — full browser session cookies. |
| **Which features require authentication?** | Publishing, Login (to store result), Video Manager, Comment Ops (writes), Message Ops, Data Ops, and high-quality (1080p+/4K) downloads. |
| **Which features work WITHOUT credentials?** | Hot monitoring, standard-quality downloads, subtitle listing, danmaku fetching, public stats, public comments listing. |
| **Where are credentials sent?** | To official Bilibili API endpoints (via `bilibili-api-python`) over HTTPS only. |
| **Are credentials persisted to disk?** | **NO** by default. Set `persist=True` or `BILIBILI_PERSIST=1` to opt in. File written with `0600` permissions. |

### Best Practices

1. 🧪 **Use a test account** — Full session cookies grant broad account access.
2. 🔒 **Prefer in-memory credentials** — Environment variables or direct params.
3. 📁 **Clean up persisted files** — `auth.clear_persisted()` or `auth.persist = False`.
4. 🐳 **Run in isolation** when possible.
5. 🌐 **Verify network traffic** — All requests go to official Bilibili domains.
6. ❌ **No third-party telemetry** in this skill's code.

### Network Endpoints Used

| Domain | Purpose |
|---|---|
| `api.bilibili.com` | Video info, stats, hot lists, subtitles, danmaku, playback URLs, comments |
| `member.bilibili.com` | Video publishing (upload, edit), creator-center analytics |
| `passport.bilibili.com` | Login (QR / password / SMS) |
| `api.vc.bilibili.com` | Private messaging |
| `message.bilibili.com` | Notifications (@, replies, likes) |
| `www.bilibili.com` | Web page / referer |
| `upos-sz-upcdnbda2.bilivideo.com` | Video file upload CDN |
| `i0.hdslb.com` / `i.hdslb.com` | Cover / image CDN |
| `data.bilibili.com` | Creator analytics |

### Credential Requirement by Module

| Module | Auth Required? | Notes |
|---|---|---|
| 🔥 Hot Monitor | ❌ No | Public APIs |
| ⬇️ Downloader | ⚠️ Optional | Required only for 1080p+ / 4K |
| 👀 Watcher | ❌ No | Public stats |
| 📝 Subtitle | ❌ No | Public subtitle APIs |
| ▶️ Player | ⚠️ Optional | Required for high-quality playback URLs |
| 📤 Publisher | ✅ **Required** | `SESSDATA` + `bili_jct` |
| 🔐 Login | ❌ No (bootstraps credentials) | The output IS the credential |
| 🎬 Video Manager | ✅ **Required** | Reads need `SESSDATA`; writes need `bili_jct` |
| 💬 Comment Ops | ⚠️ Mixed | `list` is public; all writes need `SESSDATA` + `bili_jct` |
| 📨 Message Ops | ✅ **Required** | `SESSDATA` (send also needs `bili_jct`) |
| 📊 Data Ops | ✅ **Required** | Creator-only endpoints — `SESSDATA` |

## Usage

### CLI

```bash
python main.py <skill_name> <action> [params_json]
```

### Python API

```python
import asyncio
from main import BilibiliAllInOne

app = BilibiliAllInOne()

async def demo():
    result = await app.execute("hot_monitor", "get_hot", page_size=5)
    print(result)

asyncio.run(demo())
```

---

## Skills Reference

### 1. 🔥 Hot Monitor (`bilibili_hot_monitor`)

Monitor Bilibili hot/trending videos and topics.

#### Actions

| Action | Description | Parameters |
|---|---|---|
| `get_hot` | Popular/hot videos | `page`, `page_size` |
| `get_trending` | Trending buzzwords / phrases | `limit` |
| `get_weekly` | Weekly must-watch list (or a specific week) | `number` |
| `get_rank` | Category rankings | `category`, `limit` |

#### Supported Categories

`all`, `anime`, `guochuang`, `documentary`, `douga`, `music`, `dance`, `game`, `knowledge`, `tech`, `sports`, `car`, `life`, `food`, `animal`, `kichiku`, `fashion`, `ent` / `entertainment`, `cinephile`, `movie`, `tv`, `variety`, `original`, `rookie`

#### Examples

```bash
python main.py hot_monitor get_hot '{"page_size": 10}'
python main.py hot_monitor get_trending '{"limit": 5}'
python main.py hot_monitor get_weekly
python main.py hot_monitor get_rank '{"category": "game", "limit": 10}'
```

```python
result = await app.execute("hot_monitor", "get_hot", page_size=10)
result = await app.execute("hot_monitor", "get_rank", category="game", limit=10)
```

---

### 2. ⬇️ Downloader (`bilibili_downloader`)

Download Bilibili videos with multiple quality options, batch downloading, and format selection.

#### Actions

| Action | Description | Parameters |
|---|---|---|
| `get_info` | Get video info | `url` |
| `get_formats` | List available qualities / formats | `url` |
| `download` | Download a single video part | `url`, `quality`, `output_dir`, `format`, `page` |
| `batch_download` | Download multiple videos | `urls`, `quality`, `output_dir`, `format` |

#### Quality Options

`360p`, `480p`, `720p`, `1080p` (default), `1080p+`, `1080p60`, `4k`, `hdr`, `dolby`, `8k`

#### Format Options

`mp4` (default, DASH + optional ffmpeg merge), `flv` (legacy streams), `mp3` (audio only — saved as m4a, transcode with ffmpeg if needed)

#### Examples

```bash
python main.py downloader get_info '{"url": "BV1xx411c7mD"}'
python main.py downloader get_formats '{"url": "BV1xx411c7mD"}'
python main.py downloader download '{"url": "BV1xx411c7mD", "quality": "1080p"}'
python main.py downloader download '{"url": "BV1xx411c7mD", "format": "mp3"}'
python main.py downloader batch_download '{"urls": ["BV1xx...", "BV1yy..."], "quality": "720p"}'
```

---

### 3. 👀 Watcher (`bilibili_watcher`)

Watch and track view counts, comments, likes, and other engagement metrics over time.

#### Actions

| Action | Description | Parameters |
|---|---|---|
| `watch` | Full video detail | `url` |
| `get_stats` | Current engagement stats | `url` |
| `track` | Track metrics over time | `url`, `interval` (minutes), `duration` (hours) |
| `compare` | Compare multiple videos | `urls` |

#### Examples

```bash
python main.py watcher watch '{"url": "BV1xx411c7mD"}'
python main.py watcher get_stats '{"url": "BV1xx411c7mD"}'
python main.py watcher track '{"url": "BV1xx411c7mD", "interval": 30, "duration": 12}'
python main.py watcher compare '{"urls": ["BV1xx...", "BV1yy..."]}'
```

---

### 4. 📝 Subtitle (`bilibili_subtitle`)

Download and process subtitles/CC. When no CC is available, the module automatically falls back to:
1. **Speech Recognition** — audio downloaded + transcribed with `faster-whisper` (requires `pip install faster-whisper`)
2. **Danmaku Extraction** — bullet comments exported as SRT

#### Actions

| Action | Description | Parameters |
|---|---|---|
| `list` | List available subtitles | `url` |
| `download` | Download subtitles (with auto-fallback) | `url`, `language`, `format`, `output_dir` |
| `convert` | Convert subtitle format | `input_path`, `output_format`, `output_dir` |
| `merge` | Merge subtitle files | `input_paths`, `output_path`, `output_format` |

#### Supported Formats

`srt` (default), `ass`, `vtt`, `txt`, `json`

#### Examples

```bash
python main.py subtitle list '{"url": "BV1xx411c7mD"}'
python main.py subtitle download '{"url": "BV1xx411c7mD", "language": "zh-CN", "format": "srt"}'
python main.py subtitle convert '{"input_path": "./subtitles/video.srt", "output_format": "vtt"}'
python main.py subtitle merge '{"input_paths": ["p1.srt", "p2.srt"], "output_path": "merged.srt"}'
```

---

### 5. ▶️ Player (`bilibili_player`)

Playback URLs, danmaku, playlists.

#### Actions

| Action | Description | Parameters |
|---|---|---|
| `play` | Composite info (meta + playurl) | `url`, `quality`, `page` |
| `get_playurl` | Raw playback URL data | `url`, `quality`, `page` |
| `get_danmaku` | Bullet comments | `url`, `page`, `segment` |
| `get_playlist` | Multi-part info | `url` |

#### Examples

```bash
python main.py player play '{"url": "BV1xx411c7mD", "quality": "1080p"}'
python main.py player get_playurl '{"url": "BV1xx411c7mD", "quality": "720p"}'
python main.py player get_danmaku '{"url": "BV1xx411c7mD"}'
python main.py player get_playlist '{"url": "BV1xx411c7mD"}'
```

---

### 6. 📤 Publisher (`bilibili_publisher`)

Upload & publish videos to Bilibili.

> ⚠️ **Authentication Required**: needs `SESSDATA` + `bili_jct`.

#### Actions

| Action | Description | Parameters |
|---|---|---|
| `upload` | Upload and publish | `file_path`, `title`, `description`, `tags`, `category`, `cover_path`, `dynamic`, `no_reprint`, `open_elec` |
| `draft` | Best-effort draft (uses standard upload pipeline) | same as `upload` |
| `schedule` | Schedule future publication | `file_path`, `title`, `schedule_time`, `description`, `tags`, `category`, `cover_path` |
| `edit` | Edit existing video metadata (requires re-upload) | `bvid`, `file_path`, `title`, `description`, `tags`, `cover_path` |

#### Examples

```bash
python main.py publisher upload '{"file_path": "./video.mp4", "title": "My Video", "tags": ["demo"], "category": "171"}'
python main.py publisher schedule '{"file_path": "./video.mp4", "title": "Later", "schedule_time": "2026-12-31T20:00:00+08:00"}'
```

---

### 7. 🔐 Login (`bilibili_login`)

QR, password, or SMS login. On success, credentials are written back into the shared auth so every other module sees them immediately.

#### Actions

| Action | Description | Parameters |
|---|---|---|
| `qr_start` | Generate a QR code, returns `session_id` + image (base64 + on-disk path) | `channel` (`web` / `tv`) |
| `qr_poll` | Check QR state once; `done` logs in automatically | `session_id` |
| `qr_wait` | Block-poll until done / timeout / `max_wait` | `session_id`, `max_wait`, `interval` |
| `password_login` | Username + password (requires a solved Geetest) | `username`, `password`, `geetest_validate`, `geetest_seccode`, `geetest_challenge`, `geetest_gt` |
| `sms_send` | Send SMS code (requires a solved Geetest) | `phone`, `country`, geetest 4 params |
| `sms_verify` | Verify SMS code, logs in | `phone`, `country`, `code`, `captcha_id` |
| `verify` | Check whether current credentials are valid | — |
| `logout` | Clear in-memory credentials (and the persisted file) | — |

> Geetest CAPTCHA is not solved in-process — supply `gt`, `challenge`, `validate`, `seccode` obtained externally (e.g. via a browser helper). For automation, **prefer `qr_start` + `qr_wait`**.

#### Examples

```bash
python main.py login qr_start '{"channel": "web"}'
python main.py login qr_wait '{"session_id": "<id>", "max_wait": 120}'
python main.py login verify
```

```python
start = await app.execute("login", "qr_start")
# Show QR code to user via start["qr_png_path"] or start["qr_png_base64"]
done = await app.execute("login", "qr_wait", session_id=start["session_id"])
# app.auth now holds the new credentials.
```

---

### 8. 🎬 Video Manager (`bilibili_video_manager`)

Manage your own uploads, drafts, favorites, and interact with videos.

> ⚠️ Most actions require auth; write actions additionally require `bili_jct`.

#### Actions

| Action | Description | Parameters |
|---|---|---|
| `list_my_uploads` | List your uploads by status/category | `status`, `page`, `page_size`, `order`, `tid` |
| `list_my_drafts` | List your drafts | — |
| `like` | Like / unlike a video | `url`, `status` |
| `coin` | Pay coins to a video | `url`, `num`, `like` |
| `triple` | One-click triple (like + coin + favorite) | `url` |
| `favorite` | Add to / remove from favorite folders | `url`, `add_media_ids`, `del_media_ids` |
| `add_tag` | Add a tag to your own video | `url`, `name` |
| `delete_tag` | Remove a tag from your own video | `url`, `tag_id` |
| `list_favorites` | List your favorite folders | `uid` (defaults to self) |
| `get_favorite_content` | List videos in a favorite folder | `media_id`, `page`, `keyword`, `order` |

#### Upload Status

`all` (default), `pubed`, `is_pubing`, `not_pubed`

#### Examples

```bash
python main.py video_manager list_my_uploads '{"status": "pubed", "page_size": 20}'
python main.py video_manager triple '{"url": "BV1xx411c7mD"}'
python main.py video_manager favorite '{"url": "BV1xx411c7mD", "add_media_ids": [12345]}'
python main.py video_manager list_favorites
python main.py video_manager get_favorite_content '{"media_id": 12345, "page": 1}'
```

---

### 9. 💬 Comment Ops (`bilibili_comment_ops`)

List, send, reply, like, hate, pin, delete, report — plus creator-side comment management.

> ⚠️ Write operations require `SESSDATA` + `bili_jct`.

#### Actions

| Action | Description | Parameters |
|---|---|---|
| `list` | List comments on a resource | `url` or `oid`, `resource_type`, `page`, `order` |
| `list_replies` | Sub-comments under a comment | `rpid`, `url` or `oid`, `resource_type`, `page`, `page_size` |
| `send` | Post / reply to a comment | `text`, `url` or `oid`, `resource_type`, `root`, `parent` |
| `like` | Like / unlike a comment | `rpid`, `url` or `oid`, `resource_type`, `status` |
| `hate` | Thumbs-down a comment | same as `like` |
| `pin` | Pin / unpin (UP owner only) | `rpid`, `url` or `oid`, `status` |
| `delete` | Delete your own comment | `rpid`, `url` or `oid`, `resource_type` |
| `report` | Report a comment | `rpid`, `reason`, optional `content` |
| `manage_list` | Creator-side comment list across all your videos | `keyword`, `oid`, `order`, `archive_type`, `pn`, `ps` |
| `manage_delete` | Creator-side batch delete | `oid` (int or list), `rpid` (int or list), `archive_type` |

#### Resource Types

`video` (default), `article`, `dynamic`, `dynamic_draw`, `audio`, `audio_list`, `cheese`, `manga`

#### Reply Semantics

- Direct comment on resource: no `root`, no `parent`
- Reply to a top-level comment: `root = <rpid>`
- Reply to a sub-comment: `root = <root rpid>`, `parent = <sub rpid>`

#### Examples

```bash
python main.py comment_ops list '{"url": "BV1xx411c7mD", "order": "like"}'
python main.py comment_ops send '{"url": "BV1xx411c7mD", "text": "nice video"}'
python main.py comment_ops send '{"url": "BV1xx411c7mD", "text": "thanks!", "root": 12345}'
python main.py comment_ops pin '{"url": "BV1xx411c7mD", "rpid": 12345, "status": true}'
python main.py comment_ops manage_list '{"keyword": "spam"}'
```

---

### 10. 📨 Message Ops (`bilibili_message_ops`)

Private messages & notifications.

> ⚠️ All actions require `SESSDATA`; `send` additionally requires `bili_jct`.

#### Actions

| Action | Description | Parameters |
|---|---|---|
| `list_sessions` | List conversations | `session_type` (`dm` / `notify` / `fans` / `all`) |
| `session_messages` | Last ~30 messages with a user | `talker_id`, `session_type`, `begin_seqno` |
| `session_detail` | Conversation details | `talker_id`, `session_type` |
| `send` | Send text / picture / video-share DM | `receiver_id`, one of `text` / `image_path` / `bvid` |
| `unread` | Unread counts across categories | — |
| `notifications_replies` | Received replies | `last_reply_id`, `reply_time` |
| `notifications_at` | Received @ mentions | `last_uid`, `at_time`, `last_id` |
| `notifications_likes` | Received likes | `last_id`, `like_time` |

#### Examples

```bash
python main.py message_ops list_sessions '{"session_type": "dm"}'
python main.py message_ops session_messages '{"talker_id": 12345}'
python main.py message_ops send '{"receiver_id": 12345, "text": "hi"}'
python main.py message_ops send '{"receiver_id": 12345, "image_path": "./pic.png"}'
python main.py message_ops unread
python main.py message_ops notifications_at
```

---

### 11. 📊 Data Ops (`bilibili_data_ops`)

Creator-center analytics.

> ⚠️ All actions require `SESSDATA` (creator-only endpoints).

#### Actions

| Action | Description | Parameters |
|---|---|---|
| `overview` | Overall stats for a period | `period` |
| `compare` | Compare current period vs previous | — |
| `graph` | Time-series for a metric | `period`, `metric` |
| `fan_overview` | Fan summary | `period` |
| `fan_graph` | Fan time-series | `period`, `metric` |
| `video_survey` | Category distribution of your videos | — |
| `video_playanalysis` | Completion-rate breakdown | `copyright` |
| `video_source` | Play-source distribution | — |
| `article_overview` | Article summary | — |
| `article_graph` | Article time-series | `metric` |
| `article_rank` | Article ranking | `metric` |
| `article_source` | Article read-source | — |

#### Periods

- `overview` / `graph` / `fan_overview` / `fan_graph`: `yesterday`, `week` (default), `month`, `three_month`, `total` (fan_* has no `total`)

#### Metrics

- `graph`: `play` / `visitor` / `fan` / `like` / `fav` / `share` / `comment` / `dm` / `coin` / `elec`
- `fan_graph`: `all_fans` / `new` / `follow` / `unfollow`
- `article_graph` / `article_rank`: `read` / `comment` / `share` / `coin` / `fav` / `like`
- `video_playanalysis.copyright`: `all` / `original` / `reprint`

#### Examples

```bash
python main.py data_ops overview '{"period": "week"}'
python main.py data_ops graph '{"period": "month", "metric": "play"}'
python main.py data_ops fan_graph '{"metric": "new"}'
python main.py data_ops video_playanalysis '{"copyright": "original"}'
python main.py data_ops article_rank '{"metric": "read"}'
```

---

## Project Structure

```
bilibili-all-in-one/
├── skill.json              # Skill configuration & parameter schema
├── SKILL.md                # This documentation file
├── README.md               # Project README (Chinese)
├── LICENSE                 # MIT License
├── requirements.txt        # Python dependencies
├── main.py                 # Entry point & unified BilibiliAllInOne class
└── src/
    ├── __init__.py         # Package exports
    ├── auth.py             # Credential container + Credential factory
    ├── utils.py            # Helpers (URL parsing, formatters, resolvers)
    ├── hot_monitor.py      # Hot/trending video monitoring
    ├── downloader.py       # Video downloading
    ├── watcher.py          # Video watching & stats tracking
    ├── subtitle.py         # Subtitle download / convert / merge
    ├── player.py           # Playback URLs & danmaku
    ├── publisher.py        # Video uploading & publishing
    ├── login_manager.py    # QR / password / SMS login
    ├── video_manager.py    # Own uploads / drafts / favorites / interactions
    ├── comment_ops.py      # Comment list / send / reply / manage
    ├── message_ops.py      # Private messages & notifications
    └── data_ops.py         # Creator-center data & analytics
```

## Response Format

All skill actions return a JSON object with a unified structure:

```json
{
  "success": true,
  "...": "action-specific fields"
}
```

On error:

```json
{
  "success": false,
  "message": "Error description"
}
```

## License

This project's source code is MIT-licensed.

Runtime core dependency [`bilibili-api-python`](https://github.com/Nemo2011/bilibili-api) is licensed under GPL-3.0-or-later. The library is installed via pip at runtime and its source is not vendored into this repository — please comply with GPL-3.0 if you distribute the combined work.
