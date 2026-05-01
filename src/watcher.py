"""Watch / track / compare Bilibili videos (powered by bilibili-api-python)."""

import asyncio
import inspect
import time
from typing import Any, Dict, List, Optional

from .auth import BilibiliAuth
from .utils import resolve_video


class BilibiliWatcher:
    """Wraps `bilibili_api.video.Video` for read-only stat tracking."""

    def __init__(self, auth: Optional[BilibiliAuth] = None):
        self.auth = auth
        self._tracking_data: Dict[str, List[Dict[str, Any]]] = {}

    def _cred(self):
        return self.auth.to_credential() if self.auth else None

    async def watch(self, url: str) -> Dict[str, Any]:
        """Get full video detail (info + tags + related)."""
        try:
            video = resolve_video(url, self._cred())
            detail = await video.get_detail()
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        return {
            "success": True,
            "bvid": video.get_bvid(),
            "aid": video.get_aid(),
            "detail": detail,
        }

    async def get_stats(self, url: str) -> Dict[str, Any]:
        """Get current engagement stats."""
        try:
            video = resolve_video(url, self._cred())
            info = await video.get_info()
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        stat = info.get("stat", {}) if isinstance(info, dict) else {}
        return {
            "success": True,
            "bvid": video.get_bvid(),
            "aid": video.get_aid(),
            "title": info.get("title"),
            "stats": {
                "views": stat.get("view"),
                "danmaku": stat.get("danmaku"),
                "reply": stat.get("reply"),
                "favorite": stat.get("favorite"),
                "coin": stat.get("coin"),
                "share": stat.get("share"),
                "like": stat.get("like"),
                "dislike": stat.get("dislike"),
            },
            "duration": info.get("duration"),
            "pubdate": info.get("pubdate"),
        }

    async def track(
        self, url: str, interval: int = 60, duration: int = 24
    ) -> Dict[str, Any]:
        """Track a video's stats periodically.

        Args:
            url: Video URL/BV id.
            interval: Sampling interval, in minutes.
            duration: Total tracking window, in hours.
        """
        end_at = time.time() + duration * 3600
        samples: List[Dict[str, Any]] = []
        try:
            while time.time() < end_at:
                snap = await self.get_stats(url)
                if snap.get("success"):
                    samples.append({
                        "ts": int(time.time()),
                        "stats": snap["stats"],
                    })
                await asyncio.sleep(max(1, interval) * 60)
        except asyncio.CancelledError:
            pass
        except Exception as e:  # noqa: BLE001
            return {
                "success": False,
                "message": str(e),
                "samples": samples,
            }

        self._tracking_data[url] = samples
        return {
            "success": True,
            "url": url,
            "interval_minutes": interval,
            "duration_hours": duration,
            "sample_count": len(samples),
            "samples": samples,
        }

    async def compare(self, urls: List[str]) -> Dict[str, Any]:
        """Compare engagement of multiple videos."""
        if not urls:
            return {"success": False, "message": "urls is empty"}

        results = await asyncio.gather(
            *[self.get_stats(u) for u in urls], return_exceptions=True
        )
        normalized: List[Dict[str, Any]] = []
        for u, r in zip(urls, results):
            if isinstance(r, Exception):
                normalized.append({"success": False, "url": u, "message": str(r)})
            else:
                r["url"] = u
                normalized.append(r)

        successful = [r for r in normalized if r.get("success")]
        successful.sort(key=lambda r: (r.get("stats") or {}).get("views") or 0, reverse=True)
        ranking = [
            {
                "rank": i + 1,
                "bvid": r.get("bvid"),
                "title": r.get("title"),
                "views": (r.get("stats") or {}).get("views"),
            }
            for i, r in enumerate(successful)
        ]

        return {
            "success": True,
            "total": len(urls),
            "compared": len(successful),
            "ranking": ranking,
            "results": normalized,
        }

    async def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        actions = {
            "watch": self.watch,
            "get_stats": self.get_stats,
            "track": self.track,
            "compare": self.compare,
        }
        handler = actions.get(action)
        if not handler:
            return {"success": False, "message": f"Unknown action: {action}"}
        sig = inspect.signature(handler)
        valid = {k: v for k, v in kwargs.items() if k in sig.parameters}
        return await handler(**valid)
