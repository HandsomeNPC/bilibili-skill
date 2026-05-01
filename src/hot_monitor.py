"""Hot/trending video monitor (powered by bilibili-api-python)."""

import inspect
from typing import Any, Dict, Optional

from .auth import BilibiliAuth
from .utils import CATEGORY_TID


_RANK_TYPE_NAME_MAP = {
    "all": "All",
    "anime": "Bangumi",
    "guochuang": "Guochuang",
    "documentary": "Documentary",
    "douga": "Douga",
    "music": "Music",
    "dance": "Dance",
    "game": "Game",
    "knowledge": "Knowledge",
    "tech": "Technology",
    "sports": "Sports",
    "car": "Car",
    "life": "Life",
    "food": "Food",
    "animal": "Animal",
    "kichiku": "Kichiku",
    "fashion": "Fashion",
    "ent": "Ent",
    "entertainment": "Ent",
    "cinephile": "Cinephile",
    "movie": "Movie",
    "tv": "TV",
    "variety": "Variety",
    "original": "Original",
    "rookie": "Rookie",
}


class HotMonitor:
    """Wraps `bilibili_api.hot` and `bilibili_api.rank`."""

    def __init__(self, auth: Optional[BilibiliAuth] = None):
        self.auth = auth

    def _cred(self):
        return self.auth.to_credential() if self.auth else None

    async def get_hot(self, page: int = 1, page_size: int = 20) -> Dict[str, Any]:
        try:
            from bilibili_api import hot as hot_api

            data = await hot_api.get_hot_videos(pn=page, ps=page_size)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        items = data.get("list", []) if isinstance(data, dict) else []
        return {
            "success": True,
            "page": page,
            "page_size": page_size,
            "count": len(items),
            "has_more": not data.get("no_more", True) if isinstance(data, dict) else False,
            "videos": items,
        }

    async def get_trending(self, limit: int = 20) -> Dict[str, Any]:
        try:
            from bilibili_api import hot as hot_api

            data = await hot_api.get_hot_buzzwords(page_num=1, page_size=limit)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        items = []
        if isinstance(data, dict):
            items = data.get("list") or data.get("buzzwords") or []
        return {
            "success": True,
            "count": len(items[:limit]),
            "items": items[:limit],
        }

    async def get_weekly(self, number: Optional[int] = None) -> Dict[str, Any]:
        try:
            from bilibili_api import hot as hot_api

            if number is None:
                data = await hot_api.get_weekly_hot_videos_list()
                items = data.get("list", []) if isinstance(data, dict) else []
                return {
                    "success": True,
                    "count": len(items),
                    "weeks": items,
                }
            data = await hot_api.get_weekly_hot_videos(week=number)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        videos = data.get("list", []) if isinstance(data, dict) else []
        return {
            "success": True,
            "week": number,
            "count": len(videos),
            "videos": videos,
        }

    async def get_rank(self, category: str = "all", limit: int = 20) -> Dict[str, Any]:
        try:
            from bilibili_api import rank as rank_api

            cat_key = (category or "all").lower()
            type_name = _RANK_TYPE_NAME_MAP.get(cat_key, "All")
            rank_type = getattr(rank_api.RankType, type_name, rank_api.RankType.All)
            data = await rank_api.get_rank(type_=rank_type)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        videos = []
        if isinstance(data, dict):
            videos = data.get("list") or data.get("result") or []
        return {
            "success": True,
            "category": category,
            "tid": CATEGORY_TID.get(cat_key, 0),
            "count": len(videos[:limit]),
            "videos": videos[:limit],
        }

    async def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        actions = {
            "get_hot": self.get_hot,
            "get_trending": self.get_trending,
            "get_weekly": self.get_weekly,
            "get_rank": self.get_rank,
        }
        handler = actions.get(action)
        if not handler:
            return {"success": False, "message": f"Unknown action: {action}"}
        sig = inspect.signature(handler)
        valid = {k: v for k, v in kwargs.items() if k in sig.parameters}
        return await handler(**valid)
