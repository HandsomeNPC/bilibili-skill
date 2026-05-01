"""Bilibili video downloader (powered by bilibili-api-python + httpx)."""

import asyncio
import inspect
import os
from typing import Any, Dict, List, Optional

from .auth import BilibiliAuth
from .utils import (
    DEFAULT_HEADERS,
    QUALITY_MAP,
    ensure_dir,
    resolve_video,
    sanitize_filename,
)


class BilibiliDownloader:
    """Download videos using metadata from bilibili-api, streamed with httpx.

    Bilibili's playback URL endpoint returns protected media URLs that require
    a proper Referer header; we therefore grab the URL via bilibili-api (which
    handles WBI signing / auth) and do the binary download with `httpx`.
    """

    def __init__(
        self,
        auth: Optional[BilibiliAuth] = None,
        output_dir: str = "./downloads",
    ):
        self.auth = auth
        self.output_dir = output_dir

    def _cred(self):
        return self.auth.to_credential() if self.auth else None

    async def get_info(self, url: str) -> Dict[str, Any]:
        try:
            video = resolve_video(url, self._cred())
            info = await video.get_info()
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {
            "success": True,
            "bvid": video.get_bvid(),
            "aid": video.get_aid(),
            "info": info,
        }

    async def get_formats(self, url: str) -> Dict[str, Any]:
        """List available video/audio stream formats."""
        try:
            video = resolve_video(url, self._cred())
            data = await video.get_download_url(page_index=0)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        formats: List[Dict[str, Any]] = []
        if isinstance(data, dict) and "dash" in data:
            dash = data["dash"]
            for v in dash.get("video") or []:
                formats.append({
                    "kind": "video",
                    "qn": v.get("id"),
                    "codecs": v.get("codecs"),
                    "bandwidth": v.get("bandwidth"),
                    "width": v.get("width"),
                    "height": v.get("height"),
                    "frame_rate": v.get("frame_rate"),
                })
            for a in dash.get("audio") or []:
                formats.append({
                    "kind": "audio",
                    "qn": a.get("id"),
                    "codecs": a.get("codecs"),
                    "bandwidth": a.get("bandwidth"),
                })
        elif isinstance(data, dict) and "durl" in data:
            for d in data["durl"]:
                formats.append({
                    "kind": "flv_mp4",
                    "length": d.get("length"),
                    "size": d.get("size"),
                })

        return {
            "success": True,
            "quality_map": QUALITY_MAP,
            "accept_quality": data.get("accept_quality") if isinstance(data, dict) else None,
            "accept_description": data.get("accept_description") if isinstance(data, dict) else None,
            "formats": formats,
        }

    async def download(
        self,
        url: str,
        quality: str = "1080p",
        output_dir: Optional[str] = None,
        fmt: str = "mp4",
        page: int = 1,
    ) -> Dict[str, Any]:
        """Download a single video part.

        For DASH streams this saves the best video + audio stream separately
        (ffmpeg is not required to return a result; users can merge later).
        For mp4 format=mp3 we save audio only; merging video+audio to mp4 is
        a best-effort via ffmpeg if available.
        """
        try:
            import httpx

            video = resolve_video(url, self._cred())
            info = await video.get_info()
            page_index = max(1, int(page)) - 1
            data = await video.get_download_url(page_index=page_index)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        out = ensure_dir(output_dir or self.output_dir)
        title = info.get("title", "video") if isinstance(info, dict) else "video"
        base = sanitize_filename(f"{title}_P{page}")
        target_qn = QUALITY_MAP.get(quality.lower(), 80)

        async def _stream(dl_url: str, dest: str):
            async with httpx.AsyncClient(headers=DEFAULT_HEADERS, timeout=None) as client:
                async with client.stream("GET", dl_url) as resp:
                    resp.raise_for_status()
                    with open(dest, "wb") as f:
                        async for chunk in resp.aiter_bytes(chunk_size=1 << 16):
                            if chunk:
                                f.write(chunk)

        try:
            if isinstance(data, dict) and "dash" in data:
                videos = data["dash"].get("video") or []
                audios = data["dash"].get("audio") or []
                video_choice = min(
                    videos,
                    key=lambda v: abs((v.get("id") or 0) - target_qn),
                    default=None,
                )
                audio_choice = max(
                    audios, key=lambda a: a.get("bandwidth") or 0, default=None
                ) if audios else None

                if fmt == "mp3":
                    if not audio_choice:
                        return {"success": False, "message": "No audio stream available"}
                    audio_path = os.path.join(out, base + ".m4a")
                    await _stream(audio_choice.get("baseUrl") or audio_choice.get("base_url"), audio_path)
                    return {
                        "success": True,
                        "bvid": video.get_bvid(),
                        "format": "m4a",
                        "file_path": audio_path,
                        "note": "Audio-only stream saved; transcode to mp3 with ffmpeg if needed.",
                    }

                v_path = os.path.join(out, base + ".video.m4s")
                a_path = os.path.join(out, base + ".audio.m4s")
                tasks = []
                if video_choice:
                    tasks.append(_stream(
                        video_choice.get("baseUrl") or video_choice.get("base_url"), v_path
                    ))
                if audio_choice:
                    tasks.append(_stream(
                        audio_choice.get("baseUrl") or audio_choice.get("base_url"), a_path
                    ))
                await asyncio.gather(*tasks)

                merged = os.path.join(out, base + ".mp4")
                merge_ok = await _try_ffmpeg_merge(v_path, a_path, merged)
                # Bug 12 fix: only include file paths that actually exist
                result = {
                    "success": True,
                    "bvid": video.get_bvid(),
                    "format": "mp4" if merge_ok else "m4s",
                    "quality_qn_requested": target_qn,
                    "quality_qn_served": video_choice.get("id") if video_choice else None,
                }
                if os.path.exists(v_path):
                    result["video_path"] = v_path
                if os.path.exists(a_path):
                    result["audio_path"] = a_path
                if merge_ok and os.path.exists(merged):
                    result["merged_path"] = merged
                return result

            if isinstance(data, dict) and "durl" in data and data["durl"]:
                ext = "flv" if str(data.get("format", "")).startswith("flv") else "mp4"
                dl_url = data["durl"][0].get("url")
                dest = os.path.join(out, base + "." + ext)
                await _stream(dl_url, dest)
                return {
                    "success": True,
                    "bvid": video.get_bvid(),
                    "format": ext,
                    "file_path": dest,
                }
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        return {"success": False, "message": "No downloadable stream found"}

    async def batch_download(
        self,
        urls: List[str],
        quality: str = "1080p",
        output_dir: Optional[str] = None,
        fmt: str = "mp4",
    ) -> Dict[str, Any]:
        results = []
        for u in urls or []:
            results.append(await self.download(
                url=u, quality=quality, output_dir=output_dir, fmt=fmt
            ))
        succeeded = sum(1 for r in results if r.get("success"))
        return {
            "success": True,
            "total": len(urls or []),
            "succeeded": succeeded,
            "failed": len(urls or []) - succeeded,
            "results": results,
        }

    async def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        actions = {
            "get_info": self.get_info,
            "get_formats": self.get_formats,
            "download": self.download,
            "batch_download": self.batch_download,
        }
        handler = actions.get(action)
        if not handler:
            return {"success": False, "message": f"Unknown action: {action}"}
        sig = inspect.signature(handler)
        valid = {k: v for k, v in kwargs.items() if k in sig.parameters}
        return await handler(**valid)


async def _try_ffmpeg_merge(video_path: str, audio_path: str, out_path: str) -> bool:
    """Best-effort merge using ffmpeg. Returns True on success, False otherwise."""
    if not (os.path.exists(video_path) and os.path.exists(audio_path)):
        return False
    try:
        proc = await asyncio.create_subprocess_exec(
            "ffmpeg", "-y", "-i", video_path, "-i", audio_path,
            "-c", "copy", out_path,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await proc.communicate()
        return proc.returncode == 0 and os.path.exists(out_path)
    except FileNotFoundError:
        return False
    except Exception:  # noqa: BLE001
        return False
