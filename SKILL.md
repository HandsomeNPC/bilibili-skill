---
name: bilibili-skills
description: B站运营工具箱 — 热门监控、数据分析、评论管理、私信、投稿发布、视频下载、字幕弹幕、登录管理，一站式覆盖。
version: 2.0.0
type: code
implementation: python
interface: cli-and-api
runtime: python>=3.9
languages:
  - zh-CN
tags:
  - bilibili
  - bilibili-ops
  - video-download
  - hot-trending
  - creator-analytics
  - comment-ops
  - message-ops
  - video-publish
author: wscats
license: MIT
homepage: https://github.com/wscats/bilibili-all-in-one
entry_point: main.py
install: pip3 install -r requirements.txt
---

# B站运营工具箱 (bilibili-skills)

基于 [bilibili-api-python](https://github.com/Nemo2011/bilibili-api) 的 B站运营一站式工具，覆盖热门监控、数据分析、评论管理、私信、投稿、下载、字幕弹幕、登录等全链路能力。

---

## 何时激活

当用户**明确请求**以下操作时激活（不会仅因出现 BV 号自动激活）：

| 触发词 | 模块 |
|---|---|
| 热门、热搜、排行、趋势、必看、榜单 | 🔥 hot_monitor |
| 下载、保存视频、提取音频、导出MP4 | ⬇️ downloader |
| 播放量、点赞、统计、对比、追踪 | 👀 watcher |
| 字幕、CC、SRT、ASS、字幕下载 | 📝 subtitle |
| 播放、弹幕、播放地址、分P、danmaku | ▶️ player |
| 上传、发布、投稿、定时发布、草稿 | 📤 publisher |
| 登录、扫码、二维码、退出 | 🔐 login |
| 我的视频、草稿、收藏夹、点赞、投币、三连 | 🎬 video_manager |
| 评论、回复、置顶、删评、评论管理 | 💬 comment_ops |
| 私信、DM、消息、通知、未读 | 📨 message_ops |
| 数据、创作中心、粉丝增长、完播率、看板 | 📊 data_ops |

---

## 🔐 自动登录流程

需要登录但无凭证时，**自动触发** QR 登录，不等用户说「登录」：

**Step 1 — 检查凭证**
```bash
cd ~/.hermes/skills/bilibili-skills && python3 main.py login verify '{}'
```
返回 `success: true` → 凭证有效，直接操作。
返回 `success: false` → 进入 Step 2。

**Step 2 — 生成二维码 + 发给用户**
```bash
cd ~/.hermes/skills/bilibili-skills && python3 main.py login qr_start '{"channel": "web"}'
```
返回 `session_id` + `qr_png_path`。在回复中写 `MEDIA:<qr_png_path>` 发给用户（见下方⚠️）。

**Step 3 — 等待扫码**
```bash
cd ~/.hermes/skills/bilibili-skills && python3 main.py login qr_wait '{"session_id": "<id>", "max_wait": 180}'
```
返回 `state: "done"` → 登录成功，凭证自动保存到 `~/.hermes/bilibili-credentials.json` (0600)。

**Step 4 — 继续原始请求** — CLI 自动加载凭证，直接执行。

> ⚠️ **Session 持久化**：`qr_start` 把 QrCodeLogin pickle 到 `/tmp/bili_qr_session_<id>.json`，`qr_wait` 自动恢复，可跨进程调用。

> ⚠️ **QQ 发图**：二维码必须用 `MEDIA:<path>` 写在回复文本中，gateway 会自动走 QQ 富媒体接口。**绝对不要用 send_message 工具发图**。

---

## ⚠️ 常见坑

| 坑 | 说明 |
|---|---|
| **参数名用 `url` 而非 `bvid`** | watcher / subtitle / player / downloader / video_manager 的视频标识参数都是 `url`（接受 BV号、AV号、完整链接）。传 `{"bvid": "BVxxx"}` 会 TypeError，必须传 `{"url": "BVxxx"}`。 |
| **comment_ops 用 `url` 或 `oid`+`type`** | 两种方式均可：`{"url": "BVxxx"}` 或 `{"oid": 12345, "type": 1}` |
| **login verify 返回有限字段** | `username` / `vip_type` / `level` 常为 null，这是 bilibili-api 限制。UID 一定有值。 |
| **二维码 ~3分钟过期** | 超时后重新 `qr_start` 即可。 |

---

## CLI 调用格式

```bash
cd ~/.hermes/skills/bilibili-skills && python3 main.py <模块> <动作> '<参数JSON>'
```

CLI **自动加载** `~/.hermes/bilibili-credentials.json`，无需手动传凭证。

---

## 模块速查

### 🔥 hot_monitor — 热门/热搜/排行

| 动作 | 参数 | 示例 |
|---|---|---|
| `get_hot` | `page`, `page_size` | `python3 main.py hot_monitor get_hot '{"page_size": 10}'` |
| `get_trending` | `limit` | `python3 main.py hot_monitor get_trending '{"limit": 5}'` |
| `get_weekly` | `number` | `python3 main.py hot_monitor get_weekly '{}'` |
| `get_rank` | `category`, `limit` | `python3 main.py hot_monitor get_rank '{"category": "game"}'` |

分类：all / anime / guochuang / documentary / douga / music / dance / game / knowledge / tech / sports / car / life / food / animal / kichiku / fashion / ent / cinephile / movie / tv / variety / original / rookie

> ✅ 无需凭证

---

### ⬇️ downloader — 视频下载

| 动作 | 参数 | 示例 |
|---|---|---|
| `get_info` | `url` | `python3 main.py downloader get_info '{"url": "BVxxx"}'` |
| `get_formats` | `url` | `python3 main.py downloader get_formats '{"url": "BVxxx"}'` |
| `download` | `url`, `quality`, `output_dir`, `format`, `page` | `python3 main.py downloader download '{"url": "BVxxx", "quality": "1080p"}'` |
| `batch_download` | `urls`, `quality`, `output_dir` | `python3 main.py downloader batch_download '{"urls": ["BVxxx", "BVyyy"]}'` |

画质：360p / 480p / 720p / 1080p(默认) / 1080p+ / 1080p60 / 4k / hdr / dolby / 8k
格式：mp4(默认) / flv / mp3(仅音频)

> ⚠️ 1080p+/4K 需要凭证

---

### 👀 watcher — 数据追踪

| 动作 | 参数 | 示例 |
|---|---|---|
| `watch` | `url` | `python3 main.py watcher watch '{"url": "BVxxx"}'` |
| `get_stats` | `url` | `python3 main.py watcher get_stats '{"url": "BVxxx"}'` |
| `track` | `url`, `interval`(分钟), `duration`(小时) | `python3 main.py watcher track '{"url": "BVxxx", "interval": 30}'` |
| `compare` | `urls` | `python3 main.py watcher compare '{"urls": ["BVxxx", "BVyyy"]}'` |

> ✅ 无需凭证（公开数据）

---

### 📝 subtitle — 字幕

| 动作 | 参数 | 示例 |
|---|---|---|
| `list` | `url` | `python3 main.py subtitle list '{"url": "BVxxx"}'` |
| `download` | `url`, `language`, `format`, `output_dir` | `python3 main.py subtitle download '{"url": "BVxxx", "format": "srt"}'` |
| `convert` | `input_path`, `output_format` | `python3 main.py subtitle convert '{"input_path": "./sub.srt", "output_format": "vtt"}'` |
| `merge` | `input_paths`, `output_path` | `python3 main.py subtitle merge '{"input_paths": ["p1.srt","p2.srt"], "output_path": "merged.srt"}'` |

格式：srt / ass / vtt / txt / json。无 CC 时自动 fallback 到语音识别或弹幕导出。

> ✅ 无需凭证

---

### ▶️ player — 播放/弹幕

| 动作 | 参数 | 示例 |
|---|---|---|
| `play` | `url`, `quality`, `page` | `python3 main.py player play '{"url": "BVxxx", "quality": "1080p"}'` |
| `get_playurl` | `url`, `quality`, `page` | `python3 main.py player get_playurl '{"url": "BVxxx"}'` |
| `get_danmaku` | `url`, `page`, `segment` | `python3 main.py player get_danmaku '{"url": "BVxxx"}'` |
| `get_playlist` | `url` | `python3 main.py player get_playlist '{"url": "BVxxx"}'` |

> ⚠️ 高画质需要凭证

---

### 📤 publisher — 投稿发布

| 动作 | 参数 | 示例 |
|---|---|---|
| `upload` | `file_path`, `title`, `description`, `tags`, `category`, `cover_path`, `dynamic` | `python3 main.py publisher upload '{"file_path": "./v.mp4", "title": "我的视频", "tags": ["demo"], "category": "171"}'` |
| `draft` | 同 upload | `python3 main.py publisher draft '{"file_path": "./v.mp4", "title": "草稿"}'` |
| `schedule` | 同 upload + `schedule_time` (ISO-8601) | `python3 main.py publisher schedule '{"file_path": "./v.mp4", "title": "定时", "schedule_time": "2026-12-31T20:00:00+08:00"}'` |
| `edit` | `bvid` + 同 upload 字段 | `python3 main.py publisher edit '{"bvid": "BVxxx", "title": "新标题"}'` |

> ✅ **需要凭证** (SESSDATA + bili_jct)

---

### 🔐 login — 登录管理

| 动作 | 参数 | 说明 |
|---|---|---|
| `qr_start` | `channel` (web/tv) | 生成二维码，返回 session_id + qr_png_path |
| `qr_poll` | `session_id` | 单次检查扫码状态 |
| `qr_wait` | `session_id`, `max_wait`(180), `interval`(2) | 轮询等待扫码 |
| `verify` | — | 检查当前凭证是否有效 |
| `logout` | — | 清除凭证 |

> 密码登录和短信登录需要 Geetest 验证码，不推荐使用。**优先 QR 登录**。

---

### 🎬 video_manager — 稿件管理

| 动作 | 参数 | 示例 |
|---|---|---|
| `list_my_uploads` | `status`, `page`, `page_size` | `python3 main.py video_manager list_my_uploads '{"status": "pubed"}'` |
| `list_my_drafts` | — | `python3 main.py video_manager list_my_drafts '{}'` |
| `like` | `url`, `status` (bool) | `python3 main.py video_manager like '{"url": "BVxxx", "status": true}'` |
| `coin` | `url`, `num`(1-2), `like`(bool) | `python3 main.py video_manager coin '{"url": "BVxxx", "num": 2}'` |
| `triple` | `url` | `python3 main.py video_manager triple '{"url": "BVxxx"}'` |
| `favorite` | `url`, `add_media_ids`, `del_media_ids` | `python3 main.py video_manager favorite '{"url": "BVxxx", "add_media_ids": [12345]}'` |
| `add_tag` | `url`, `name` | `python3 main.py video_manager add_tag '{"url": "BVxxx", "name": "标签"}'` |
| `list_favorites` | `uid` | `python3 main.py video_manager list_favorites '{}'` |

> ✅ **需要凭证**（读需 SESSDATA，写需 bili_jct）

---

### 💬 comment_ops — 评论管理

| 动作 | 参数 | 示例 |
|---|---|---|
| `list` | `url` 或 `oid`+`type`, `page`, `order` | `python3 main.py comment_ops list '{"url": "BVxxx", "order": "like"}'` |
| `list_replies` | `rpid`, `url` 或 `oid`+`type` | `python3 main.py comment_ops list_replies '{"rpid": 12345, "url": "BVxxx"}'` |
| `send` | `text`, `url` 或 `oid`+`type`, `root`, `parent` | `python3 main.py comment_ops send '{"url": "BVxxx", "text": "好视频"}'` |
| `like` | `rpid`, `url` 或 `oid`+`type`, `status` | `python3 main.py comment_ops like '{"rpid": 12345, "url": "BVxxx"}'` |
| `pin` | `rpid`, `url` 或 `oid`+`type`, `status` | `python3 main.py comment_ops pin '{"rpid": 12345, "url": "BVxxx"}'` |
| `delete` | `rpid`, `url` 或 `oid`+`type` | `python3 main.py comment_ops delete '{"rpid": 12345, "url": "BVxxx"}'` |
| `manage_list` | `keyword`, `oid`, `order` | `python3 main.py comment_ops manage_list '{"keyword": "spam"}'` |
| `manage_delete` | `oid`, `rpid`, `archive_type` | `python3 main.py comment_ops manage_delete '{"oid": 12345, "rpid": [111,222]}'` |

resource_type：video / article / dynamic / audio / manga
回复语义：直接评论无 root/parent；回复顶层评论 root=rpid；回复子评论 root+parent

> ⚠️ list 无需凭证；写操作需 SESSDATA + bili_jct

---

### 📨 message_ops — 私信/通知

| 动作 | 参数 | 示例 |
|---|---|---|
| `list_sessions` | `session_type` (dm/notify/fans/all) | `python3 main.py message_ops list_sessions '{"session_type": "dm"}'` |
| `session_messages` | `talker_id`, `begin_seqno` | `python3 main.py message_ops session_messages '{"talker_id": 12345}'` |
| `send` | `receiver_id`, `text` 或 `image_path` 或 `bvid` | `python3 main.py message_ops send '{"receiver_id": 12345, "text": "hi"}'` |
| `unread` | — | `python3 main.py message_ops unread '{}'` |
| `notifications_replies` | `last_reply_id` | `python3 main.py message_ops notifications_replies '{}'` |
| `notifications_at` | `last_uid`, `at_time` | `python3 main.py message_ops notifications_at '{}'` |
| `notifications_likes` | `last_id`, `like_time` | `python3 main.py message_ops notifications_likes '{}'` |

> ✅ **需要凭证** (SESSDATA，send 还需 bili_jct)

---

### 📊 data_ops — 创作中心数据

| 动作 | 参数 | 示例 |
|---|---|---|
| `overview` | `period` | `python3 main.py data_ops overview '{"period": "week"}'` |
| `compare` | — | `python3 main.py data_ops compare '{}'` |
| `graph` | `period`, `metric` | `python3 main.py data_ops graph '{"period": "month", "metric": "play"}'` |
| `fan_overview` | `period` | `python3 main.py data_ops fan_overview '{"period": "week"}'` |
| `fan_graph` | `period`, `metric` | `python3 main.py data_ops fan_graph '{"metric": "new"}'` |
| `video_survey` | — | `python3 main.py data_ops video_survey '{}'` |
| `video_playanalysis` | `copyright` (all/original/reprint) | `python3 main.py data_ops video_playanalysis '{"copyright": "original"}'` |
| `video_source` | — | `python3 main.py data_ops video_source '{}'` |

period：yesterday / week(默认) / month / three_month / total
graph metrics：play / visitor / fan / like / fav / share / comment / dm / coin / elec
fan_graph metrics：all_fans / new / follow / unfollow

> ✅ **需要凭证** (SESSDATA，创作中心专属)

---

## 凭证说明

| 模块 | 需要凭证？ |
|---|---|
| 🔥 hot_monitor | ❌ |
| ⬇️ downloader | ⚠️ 仅 1080p+/4K |
| 👀 watcher | ❌ |
| 📝 subtitle | ❌ |
| ▶️ player | ⚠️ 仅高画质 |
| 📤 publisher | ✅ 必须 |
| 🔐 login | ❌ (它就是获取凭证) |
| 🎬 video_manager | ✅ 必须 |
| 💬 comment_ops | ⚠️ 读无需，写需要 |
| 📨 message_ops | ✅ 必须 |
| 📊 data_ops | ✅ 必须 |

凭证文件：`~/.hermes/bilibili-credentials.json` (0600权限)，CLI 自动加载。

---

## 验证

快速健康检查（凭证 + 4个核心模块）：
```bash
bash ~/.hermes/skills/bilibili-skills/scripts/smoke-test.sh
```

---

## 📚 参考文档

- [`references/qr-login-architecture.md`](references/qr-login-architecture.md) — QR登录跨进程方案、pickle持久化细节、QQ富媒体机制、全部坑点记录

---

> **文档风格**：中文、表格化、运营导向。每个模块用表格而非大段文字；坑点前置；砍掉重复的安装/配置说明（CLI自动加载凭证，无需手动配置）。