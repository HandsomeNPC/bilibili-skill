"""Creator data / analytics (powered by bilibili_api.creative_center)."""

import inspect
from typing import Any, Dict, Optional

from .auth import BilibiliAuth


_GRAPH_PERIOD_MAP = {
    "yesterday": "YESTERDAY",
    "week": "WEEK",
    "month": "MONTH",
    "three_month": "THREE_MONTH",
    "total": "TOTAL",
}

_FAN_PERIOD_MAP = {
    "yesterday": "YESTERDAY",
    "week": "WEEK",
    "month": "MONTH",
    "three_month": "THREE_MONTH",
}

_GRAPH_TYPE_MAP = {
    "play": "PLAY",
    "visitor": "VISITOR",
    "fan": "FAN",
    "like": "LIKE",
    "fav": "FAV",
    "share": "SHARE",
    "comment": "COMMENT",
    "dm": "DAMKU",
    "danmaku": "DAMKU",
    "coin": "COIN",
    "elec": "ELEC",
}

_FAN_GRAPH_TYPE_MAP = {
    "all_fans": "ALL_FANS",
    "new": "NEW_FANS",
    "fan": "NEW_FANS",
    "follow": "FOLLOW",
    "unfollow": "UNFOLLOW",
}

_ARTICLE_METRIC_MAP = {
    "read": "READ",
    "comment": "COMMENT",
    "share": "SHARE",
    "coin": "COIN",
    "fav": "FAV",
    "like": "LIKE",
}

_COPYRIGHT_MAP = {"all": "ALL", "original": "ORIGINAL", "reprint": "REPRINT"}


class DataOps:
    """Wraps `bilibili_api.creative_center` data / analytics endpoints."""

    def __init__(self, auth: BilibiliAuth):
        self.auth = auth

    def _cred(self):
        return self.auth.to_credential() if self.auth else None

    def _require(self) -> Optional[Dict[str, Any]]:
        if not self.auth or not self.auth.is_authenticated:
            return {"success": False, "message": "Authentication required"}
        return None

    async def overview(self, period: str = "week") -> Dict[str, Any]:
        err = self._require()
        if err:
            return err
        try:
            from bilibili_api import creative_center as cc

            p = getattr(cc.GraphPeriod, _GRAPH_PERIOD_MAP.get(period, "WEEK"))
            data = await cc.get_overview(self._cred(), period=p)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "period": period, "data": data}

    async def compare(self) -> Dict[str, Any]:
        err = self._require()
        if err:
            return err
        try:
            from bilibili_api import creative_center as cc

            data = await cc.get_compare(self._cred())
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def graph(self, period: str = "week", metric: str = "play") -> Dict[str, Any]:
        err = self._require()
        if err:
            return err
        try:
            from bilibili_api import creative_center as cc

            p = getattr(cc.GraphPeriod, _GRAPH_PERIOD_MAP.get(period, "WEEK"))
            m = getattr(cc.GraphType, _GRAPH_TYPE_MAP.get(metric, "PLAY"))
            data = await cc.get_graph(self._cred(), period=p, graph_type=m)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "period": period, "metric": metric, "data": data}

    async def fan_overview(self, period: str = "week") -> Dict[str, Any]:
        err = self._require()
        if err:
            return err
        try:
            from bilibili_api import creative_center as cc

            p = getattr(cc.FanGraphPeriod, _FAN_PERIOD_MAP.get(period, "WEEK"))
            data = await cc.get_fan_overview(self._cred(), period=p)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "period": period, "data": data}

    async def fan_graph(
        self, period: str = "week", metric: str = "all_fans"
    ) -> Dict[str, Any]:
        err = self._require()
        if err:
            return err
        try:
            from bilibili_api import creative_center as cc

            p = getattr(cc.FanGraphPeriod, _FAN_PERIOD_MAP.get(period, "WEEK"))
            t = getattr(cc.FanGraphType, _FAN_GRAPH_TYPE_MAP.get(metric, "ALL_FANS"))
            data = await cc.get_fan_graph(self._cred(), period=p, graph_type=t)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "period": period, "metric": metric, "data": data}

    async def video_survey(self) -> Dict[str, Any]:
        err = self._require()
        if err:
            return err
        try:
            from bilibili_api import creative_center as cc

            data = await cc.get_video_survey(self._cred())
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def video_playanalysis(self, copyright: str = "all") -> Dict[str, Any]:
        err = self._require()
        if err:
            return err
        try:
            from bilibili_api import creative_center as cc

            c = getattr(cc.Copyright, _COPYRIGHT_MAP.get(copyright, "ALL"))
            data = await cc.get_video_playanalysis(self._cred(), copyright=c)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "copyright": copyright, "data": data}

    async def video_source(self) -> Dict[str, Any]:
        err = self._require()
        if err:
            return err
        try:
            from bilibili_api import creative_center as cc

            data = await cc.get_video_source(self._cred())
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def article_overview(self) -> Dict[str, Any]:
        err = self._require()
        if err:
            return err
        try:
            from bilibili_api import creative_center as cc

            data = await cc.get_article_overview(self._cred())
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def article_graph(self, metric: str = "read") -> Dict[str, Any]:
        err = self._require()
        if err:
            return err
        try:
            from bilibili_api import creative_center as cc

            t = getattr(cc.ArticleInfoType, _ARTICLE_METRIC_MAP.get(metric, "READ"))
            data = await cc.get_article_graph(self._cred(), graph_type=t)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "metric": metric, "data": data}

    async def article_rank(self, metric: str = "read") -> Dict[str, Any]:
        err = self._require()
        if err:
            return err
        try:
            from bilibili_api import creative_center as cc

            t = getattr(cc.ArticleInfoType, _ARTICLE_METRIC_MAP.get(metric, "READ"))
            data = await cc.get_article_rank(self._cred(), rank_type=t)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "metric": metric, "data": data}

    async def article_source(self) -> Dict[str, Any]:
        err = self._require()
        if err:
            return err
        try:
            from bilibili_api import creative_center as cc

            data = await cc.get_article_source(self._cred())
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        actions = {
            "overview": self.overview,
            "compare": self.compare,
            "graph": self.graph,
            "fan_overview": self.fan_overview,
            "fan_graph": self.fan_graph,
            "video_survey": self.video_survey,
            "video_playanalysis": self.video_playanalysis,
            "video_source": self.video_source,
            "article_overview": self.article_overview,
            "article_graph": self.article_graph,
            "article_rank": self.article_rank,
            "article_source": self.article_source,
        }
        handler = actions.get(action)
        if not handler:
            return {"success": False, "message": f"Unknown action: {action}"}
        sig = inspect.signature(handler)
        valid = {k: v for k, v in kwargs.items() if k in sig.parameters}
        return await handler(**valid)
