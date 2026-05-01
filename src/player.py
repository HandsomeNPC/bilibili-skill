"""Bilibili video playback / playlist / danmaku (powered by bilibili-api-python)."""

import inspect
from typing import Any, Dict, List, Optional

from .auth import BilibiliAuth
from .utils import resolve_video


class BilibiliPlayer:
    """Wraps `bilibili_api.video.Video` for playback URLs and danmaku."""

    def __init__(self, auth: Optional[BilibiliAuth] = None):
        self.auth = auth

    def _cred(self):
        return self.auth.to_credential() if self.auth else None

    async def play(
        self, url: str, quality: str = "1080p", page: int = 1
    ) -> Dict[str, Any]:
        """Composite info: video meta + playurl + first danmaku segment."""
        try:
            video = resolve_video(url, self._cred())
            info = await video.get_info()
            page_index = max(1, int(page)) - 1
            playurl = await video.get_download_url(page_index=page_index)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        return {
            "success": True,
            "bvid": video.get_bvid(),
            "aid": video.get_aid(),
            "title": info.get("title") if isinstance(info, dict) else None,
            "page": page,
            "quality": quality,
            "playurl": playurl,
        }

    async def get_playurl(
        self, url: str, quality: str = "1080p", page: int = 1
    ) -> Dict[str, Any]:
        """Get raw download/playback URL data from Bilibili."""
        try:
            video = resolve_video(url, self._cred())
            page_index = max(1, int(page)) - 1
            data = await video.get_download_url(page_index=page_index)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        return {
            "success": True,
            "bvid": video.get_bvid(),
            "page": page,
            "quality": quality,
            "data": data,
        }

    async def get_danmaku(
        self,
        url: str,
        page: int = 1,
        segment: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Fetch danmaku for a video (or one 6-minute segment)."""
        try:
            video = resolve_video(url, self._cred())
            page_index = max(1, int(page)) - 1
            kwargs: Dict[str, Any] = {"page_index": page_index}
            if segment is not None:
                seg = max(0, int(segment))
                kwargs["from_seg"] = seg
                kwargs["to_seg"] = seg
            danmakus = await video.get_danmakus(**kwargs)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        items: List[Dict[str, Any]] = []
        for dm in danmakus:
            items.append({
                "id": getattr(dm, "id_", None),
                "time": getattr(dm, "dm_time", None),
                "mode": getattr(dm, "mode", None),
                "font_size": getattr(dm, "font_size", None),
                "color": getattr(dm, "color", None),
                "text": getattr(dm, "text", None),
                "send_time": getattr(dm, "send_time", None),
                "crc32_id": getattr(dm, "crc32_id", None),
                "weight": getattr(dm, "weight", None),
            })
        return {
            "success": True,
            "bvid": video.get_bvid(),
            "page": page,
            "segment": segment,
            "count": len(items),
            "danmakus": items,
        }

    async def get_playlist(self, url: str) -> Dict[str, Any]:
        """Get all parts (P1, P2, ...) of a multi-part video."""
        try:
            video = resolve_video(url, self._cred())
            pages = await video.get_pages()
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        return {
            "success": True,
            "bvid": video.get_bvid(),
            "count": len(pages or []),
            "pages": pages or [],
        }

    async def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        actions = {
            "play": self.play,
            "get_playurl": self.get_playurl,
            "get_danmaku": self.get_danmaku,
            "get_playlist": self.get_playlist,
        }
        handler = actions.get(action)
        if not handler:
            return {"success": False, "message": f"Unknown action: {action}"}
        sig = inspect.signature(handler)
        valid = {k: v for k, v in kwargs.items() if k in sig.parameters}
        return await handler(**valid)
