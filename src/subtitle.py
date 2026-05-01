"""Bilibili subtitle download / convert (powered by bilibili-api-python).

Provides:
- list           : enumerate all subtitle tracks for a video
- download       : fetch a CC subtitle in srt/ass/vtt/txt/json. When no CC
                   subtitle exists, falls back to (1) faster-whisper speech
                   recognition (optional dep) and (2) danmaku-as-subtitle.
- convert        : convert a local subtitle file between formats
- merge          : concatenate multiple local subtitle files

The CC payload returned by Bilibili is a JSON document with a `body` array
of `{from, to, content}` entries — we render that into the requested format.
"""

import inspect
import json
import os
from typing import Any, Dict, List, Optional

from .auth import BilibiliAuth
from .utils import (
    DEFAULT_HEADERS,
    ensure_dir,
    resolve_video,
    sanitize_filename,
)


class SubtitleDownloader:
    """Wraps `bilibili_api.video.Video.get_subtitle` with format conversion."""

    def __init__(
        self,
        auth: Optional[BilibiliAuth] = None,
        output_dir: str = "./subtitles",
        downloader=None,
        player=None,
    ):
        self.auth = auth
        self.output_dir = output_dir
        self.downloader = downloader  # optional injection
        self.player = player

    def _cred(self):
        return self.auth.to_credential() if self.auth else None

    async def _get_first_cid(self, video) -> Optional[int]:
        try:
            pages = await video.get_pages()
            if pages:
                return pages[0].get("cid")
        except Exception:  # noqa: BLE001
            pass
        return None

    async def list(self, url: str) -> Dict[str, Any]:
        try:
            video = resolve_video(url, self._cred())
            cid = await self._get_first_cid(video)
            if cid is None:
                return {"success": False, "message": "Cannot resolve video cid"}
            sub = await video.get_subtitle(cid=cid)
        except Exception as e:  # noqa: BLE001
            msg = str(e)
            if "sessdata" in msg.lower() or "Credential" in msg:
                msg = (
                    "Bilibili now requires login for the subtitle API. "
                    "Log in via `login qr_start` + `qr_wait`, or set BILIBILI_SESSDATA."
                )
            return {"success": False, "message": msg}

        subtitles = []
        if isinstance(sub, dict):
            subtitles = (sub.get("subtitles") or sub.get("subtitle") or [])
        return {
            "success": True,
            "bvid": video.get_bvid(),
            "cid": cid,
            "count": len(subtitles),
            "subtitles": [
                {
                    "lan": s.get("lan"),
                    "lan_doc": s.get("lan_doc"),
                    "subtitle_url": s.get("subtitle_url"),
                    "id": s.get("id"),
                }
                for s in subtitles
            ],
        }

    async def download(
        self,
        url: str,
        language: str = "zh-CN",
        format: str = "srt",
        output_dir: Optional[str] = None,
    ) -> Dict[str, Any]:
        try:
            video = resolve_video(url, self._cred())
            info = await video.get_info()
            cid = await self._get_first_cid(video)
            if cid is None:
                return {"success": False, "message": "Cannot resolve video cid"}
            sub_meta = await video.get_subtitle(cid=cid)
        except Exception as e:  # noqa: BLE001
            msg = str(e)
            if "sessdata" in msg.lower() or "Credential" in msg:
                msg = (
                    "Bilibili now requires login for the subtitle API. "
                    "Log in via `login qr_start` + `qr_wait`, or set BILIBILI_SESSDATA."
                )
            return {"success": False, "message": msg}

        out = ensure_dir(output_dir or self.output_dir)
        title = info.get("title", "video") if isinstance(info, dict) else "video"
        base = sanitize_filename(title)

        subtitles = []
        if isinstance(sub_meta, dict):
            subtitles = sub_meta.get("subtitles") or sub_meta.get("subtitle") or []

        # Bug 17 fix: exact match first, then prefix match with full language code.
        chosen = None
        for s in subtitles:
            lan = (s.get("lan") or "").lower()
            if lan == language.lower():
                chosen = s
                break
        if chosen is None:
            lang_prefix = language.lower().split("-")[0]
            for s in subtitles:
                lan = (s.get("lan") or "").lower()
                if lan.startswith(lang_prefix + "-") or lan == lang_prefix:
                    chosen = s
                    break
        if chosen is None and subtitles:
            chosen = subtitles[0]

        if chosen is not None:
            sub_url = chosen.get("subtitle_url") or ""
            if sub_url.startswith("//"):
                sub_url = "https:" + sub_url
            try:
                import httpx  # Bug 13: lazy import — only needed for CC download
                async with httpx.AsyncClient(headers=DEFAULT_HEADERS, timeout=30.0) as client:
                    resp = await client.get(sub_url)
                    resp.raise_for_status()
                    payload = resp.json()
            except Exception as e:  # noqa: BLE001
                return {"success": False, "message": f"Fetch CC failed: {e}"}

            entries = payload.get("body", []) if isinstance(payload, dict) else []
            ext = format.lower()
            filename = f"{base}.{chosen.get('lan') or language}.{ext}"
            dest = os.path.join(out, sanitize_filename(filename))
            _write_subtitle(entries, dest, ext)
            return {
                "success": True,
                "source": "cc",
                "language": chosen.get("lan"),
                "filepath": dest,
                "entries": len(entries),
            }

        # Fallbacks
        result: Dict[str, Any] = {
            "success": True,
            "source": "fallback",
            "message": "No CC subtitle available; ran fallback strategies.",
        }

        # 1) Speech recognition
        try:
            from faster_whisper import WhisperModel  # noqa: F401  # presence check
            transcribed = await self._fallback_whisper(video, info, out, base)
            result["transcription"] = transcribed
        except Exception as e:  # noqa: BLE001
            result["transcription"] = {"success": False, "message": str(e)}

        # 2) Danmaku as subtitle
        try:
            danmaku_result = await self._fallback_danmaku(video, info, out, base)
            result["danmaku"] = danmaku_result
        except Exception as e:  # noqa: BLE001
            result["danmaku"] = {"success": False, "message": str(e)}

        return result

    async def convert(
        self,
        input_path: str,
        output_format: str = "srt",
        output_dir: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not os.path.exists(input_path):
            return {"success": False, "message": f"File not found: {input_path}"}

        try:
            entries = _read_subtitle(input_path)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": f"Parse failed: {e}"}

        out = ensure_dir(output_dir or self.output_dir)
        base = os.path.splitext(os.path.basename(input_path))[0]
        ext = output_format.lower()
        dest = os.path.join(out, sanitize_filename(f"{base}.{ext}"))
        _write_subtitle(entries, dest, ext)
        return {
            "success": True,
            "input": input_path,
            "output": dest,
            "entries": len(entries),
        }

    async def merge(
        self,
        input_paths: List[str],
        output_path: str,
        output_format: Optional[str] = None,
    ) -> Dict[str, Any]:
        all_entries: List[Dict[str, Any]] = []
        offset = 0.0
        for p in input_paths or []:
            if not os.path.exists(p):
                return {"success": False, "message": f"File not found: {p}"}
            entries = _read_subtitle(p)
            for e in entries:
                e2 = dict(e)
                e2["from"] = (e.get("from") or 0) + offset
                e2["to"] = (e.get("to") or 0) + offset
                all_entries.append(e2)
            if entries:
                offset = all_entries[-1]["to"]

        ext = (output_format or os.path.splitext(output_path)[1].lstrip(".") or "srt").lower()
        ensure_dir(os.path.dirname(output_path) or ".")
        _write_subtitle(all_entries, output_path, ext)
        return {
            "success": True,
            "files": list(input_paths or []),
            "output": output_path,
            "entries": len(all_entries),
        }

    async def _fallback_whisper(self, video, info, out_dir, base) -> Dict[str, Any]:
        """Use faster-whisper to transcribe the video's audio track."""
        import asyncio
        from faster_whisper import WhisperModel

        if self.downloader is None:
            return {"success": False, "message": "Downloader not available for fallback"}
        dl = await self.downloader.download(
            url=video.get_bvid(),
            quality="360p",
            output_dir=out_dir,
            format="mp3",
        )
        if not dl.get("success"):
            return {"success": False, "message": dl.get("message", "audio download failed")}
        audio_path = dl.get("file_path") or dl.get("audio_path")
        if not audio_path or not os.path.exists(audio_path):
            return {"success": False, "message": "Audio file missing after download"}

        model = WhisperModel("base", device="cpu", compute_type="int8")
        # Bug 3 fix: Whisper transcription is CPU-bound and blocks the
        # asyncio event loop for minutes. Run it in a thread pool instead.
        def _transcribe():
            segments, _ = model.transcribe(audio_path)
            return [
                {"from": s.start, "to": s.end, "content": s.text.strip()}
                for s in segments
            ]
        entries = await asyncio.to_thread(_transcribe)
        dest = os.path.join(out_dir, sanitize_filename(f"{base}_transcribed.srt"))
        _write_subtitle(entries, dest, "srt")
        return {"success": True, "filepath": dest, "entries": len(entries)}

    async def _fallback_danmaku(self, video, info, out_dir, base) -> Dict[str, Any]:
        danmakus = await video.get_danmakus(page_index=0)
        entries = []
        for dm in danmakus:
            t = getattr(dm, "dm_time", 0) or 0
            entries.append({
                "from": t,
                "to": t + 4,
                "content": getattr(dm, "text", "") or "",
            })
        entries.sort(key=lambda e: e["from"])
        dest = os.path.join(out_dir, sanitize_filename(f"{base}_danmaku.srt"))
        _write_subtitle(entries, dest, "srt")
        return {"success": True, "filepath": dest, "entries": len(entries)}

    async def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        actions = {
            "list": self.list,
            "download": self.download,
            "convert": self.convert,
            "merge": self.merge,
        }
        handler = actions.get(action)
        if not handler:
            return {"success": False, "message": f"Unknown action: {action}"}
        sig = inspect.signature(handler)
        valid = {k: v for k, v in kwargs.items() if k in sig.parameters}
        return await handler(**valid)


# ---------------------------------------------------------------------------
# Format helpers
# ---------------------------------------------------------------------------

def _fmt_ts(seconds: float, sep: str = ",") -> str:
    if seconds is None:
        seconds = 0
    seconds = max(0.0, float(seconds))
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    # Bug 15 fix: round() can produce 1000ms; clamp to 999.
    millis = min(999, int(round((seconds - int(seconds)) * 1000)))
    return f"{hours:02d}:{minutes:02d}:{secs:02d}{sep}{millis:03d}"


def _write_subtitle(entries: List[Dict[str, Any]], dest: str, ext: str) -> None:
    ext = ext.lower()
    if ext == "json":
        with open(dest, "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)
        return
    if ext == "txt":
        with open(dest, "w", encoding="utf-8") as f:
            for e in entries:
                f.write((e.get("content") or "") + "\n")
        return
    if ext == "vtt":
        with open(dest, "w", encoding="utf-8") as f:
            f.write("WEBVTT\n\n")
            for i, e in enumerate(entries, 1):
                f.write(f"{i}\n")
                f.write(f"{_fmt_ts(e.get('from'), '.')} --> {_fmt_ts(e.get('to'), '.')}\n")
                f.write((e.get("content") or "") + "\n\n")
        return
    if ext == "ass":
        with open(dest, "w", encoding="utf-8") as f:
            f.write("[Script Info]\nScriptType: v4.00+\n\n[Events]\n")
            f.write("Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
            for e in entries:
                start = _fmt_ts(e.get("from"), ".")[:-1]
                end = _fmt_ts(e.get("to"), ".")[:-1]
                f.write(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{(e.get('content') or '').replace(chr(10), ' ')}\n")
        return
    # default: srt
    with open(dest, "w", encoding="utf-8") as f:
        for i, e in enumerate(entries, 1):
            f.write(f"{i}\n")
            f.write(f"{_fmt_ts(e.get('from'))} --> {_fmt_ts(e.get('to'))}\n")
            f.write((e.get("content") or "") + "\n\n")


def _parse_ts(ts: str) -> float:
    ts = ts.strip().replace(",", ".")
    parts = ts.split(":")
    # Bug 16 fix: support both HH:MM:SS.ms and MM:SS.ms formats.
    if len(parts) == 3:
        h, m, rest = parts
        return int(h) * 3600 + int(m) * 60 + float(rest)
    elif len(parts) == 2:
        m, rest = parts
        return int(m) * 60 + float(rest)
    else:
        return float(ts)


def _read_subtitle(path: str) -> List[Dict[str, Any]]:
    ext = os.path.splitext(path)[1].lstrip(".").lower()
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    if ext == "json":
        data = json.loads(text)
        if isinstance(data, dict) and "body" in data:
            return data["body"]
        if isinstance(data, list):
            return data
        return []

    if ext in ("srt", "vtt"):
        entries: List[Dict[str, Any]] = []
        block: List[str] = []
        for raw in text.splitlines() + [""]:
            line = raw.rstrip("\r")
            if line.strip() == "":
                if block:
                    timing_idx = 0
                    if block and "-->" not in block[0]:
                        timing_idx = 1
                    if timing_idx < len(block) and "-->" in block[timing_idx]:
                        start, end = [s.strip() for s in block[timing_idx].split("-->")]
                        content = "\n".join(block[timing_idx + 1:]).strip()
                        try:
                            entries.append({
                                "from": _parse_ts(start),
                                "to": _parse_ts(end),
                                "content": content,
                            })
                        except Exception:  # noqa: BLE001
                            pass
                    block = []
            else:
                block.append(line)
        return entries

    if ext == "txt":
        return [{"from": 0, "to": 0, "content": l} for l in text.splitlines() if l.strip()]

    raise ValueError(f"Unsupported subtitle format: {ext}")
