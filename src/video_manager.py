"""Manage your own videos & favorites (powered by bilibili-api-python).

Wraps:
- bilibili_api.creative_center  (own uploads / drafts)
- bilibili_api.video.Video       (like / coin / triple / favorite / tag)
- bilibili_api.favorite_list     (favorite folders)
"""

import inspect
from typing import Any, Dict, List, Optional

from .auth import BilibiliAuth
from .utils import resolve_video


_UPLOAD_STATUS_MAP = {
    "all": "ALL",
    "pubed": "PUBED",
    "is_pubing": "IS_PUBING",
    "not_pubed": "NOT_PUBED",
}

_UPLOAD_ORDER_MAP = {
    "click": "CLICK",
    "stow": "STOW",
    "senddate": "SENDDATE",
    "dm_count": "DM_COUNT",
    "comment_count": "COMMENT_COUNT",
}


class VideoManager:
    """High-level operations on the authenticated user's own videos."""

    def __init__(self, auth: BilibiliAuth):
        self.auth = auth

    def _cred(self):
        return self.auth.to_credential() if self.auth else None

    def _require_auth(self) -> Optional[Dict[str, Any]]:
        if not self.auth or not self.auth.is_authenticated:
            return {"success": False, "message": "Authentication required"}
        return None

    def _require_csrf(self) -> Optional[Dict[str, Any]]:
        if not self.auth or not self.auth.has_csrf:
            return {"success": False, "message": "Authentication with bili_jct required"}
        return None

    async def list_my_uploads(
        self,
        status: str = "all",
        page: int = 1,
        page_size: int = 10,
        order: str = "senddate",
        tid: Optional[int] = None,
    ) -> Dict[str, Any]:
        err = self._require_auth()
        if err:
            return err
        try:
            from bilibili_api import creative_center as cc

            status_enum = getattr(cc.UploadManagerStatus, _UPLOAD_STATUS_MAP.get(status, "ALL"))
            order_enum = getattr(cc.UploadManagerOrder, _UPLOAD_ORDER_MAP.get(order, "SENDDATE"))
            data = await cc.get_video_upload_manager_info(
                self._cred(), pn=page, ps=page_size,
                order=order_enum, tid=tid, status=status_enum,
            )
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def list_my_drafts(self) -> Dict[str, Any]:
        err = self._require_auth()
        if err:
            return err
        try:
            from bilibili_api import creative_center as cc

            data = await cc.get_video_draft_upload_manager_info(self._cred())
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def like(self, url: str, status: bool = True) -> Dict[str, Any]:
        err = self._require_csrf()
        if err:
            return err
        try:
            video = resolve_video(url, self._cred())
            data = await video.like(status=status)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "bvid": video.get_bvid(), "data": data}

    async def coin(self, url: str, num: int = 1, like: bool = False) -> Dict[str, Any]:
        err = self._require_csrf()
        if err:
            return err
        try:
            video = resolve_video(url, self._cred())
            data = await video.pay_coin(num=num, like=like)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "bvid": video.get_bvid(), "data": data}

    async def triple(self, url: str) -> Dict[str, Any]:
        err = self._require_csrf()
        if err:
            return err
        try:
            video = resolve_video(url, self._cred())
            data = await video.triple()
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "bvid": video.get_bvid(), "data": data}

    async def favorite(
        self,
        url: str,
        add_media_ids: Optional[List[int]] = None,
        del_media_ids: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        err = self._require_csrf()
        if err:
            return err
        try:
            video = resolve_video(url, self._cred())
            data = await video.set_favorite(
                add_media_ids=list(add_media_ids or []),
                del_media_ids=list(del_media_ids or []),
            )
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "bvid": video.get_bvid(), "data": data}

    async def add_tag(self, url: str, name: str) -> Dict[str, Any]:
        err = self._require_csrf()
        if err:
            return err
        try:
            video = resolve_video(url, self._cred())
            data = await video.add_tag(name=name)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "bvid": video.get_bvid(), "data": data}

    async def delete_tag(self, url: str, tag_id: int) -> Dict[str, Any]:
        err = self._require_csrf()
        if err:
            return err
        try:
            video = resolve_video(url, self._cred())
            data = await video.delete_tag(tag_id=int(tag_id))
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "bvid": video.get_bvid(), "data": data}

    async def list_favorites(self, uid: Optional[int] = None) -> Dict[str, Any]:
        err = self._require_auth()
        if err:
            return err
        try:
            from bilibili_api import favorite_list as fl

            target_uid = uid
            if target_uid is None:
                if self.auth.dedeuserid:
                    target_uid = int(self.auth.dedeuserid)
                else:
                    from bilibili_api.user import get_self_info

                    info = await get_self_info(self._cred())
                    target_uid = info.get("mid")
                    if target_uid is None:
                        return {
                            "success": False,
                            "message": "Cannot determine uid: dedeuserid not set and self_info API returned no mid",
                        }
            data = await fl.get_video_favorite_list(uid=int(target_uid), credential=self._cred())
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "uid": target_uid, "data": data}

    async def get_favorite_content(
        self,
        media_id: int,
        page: int = 1,
        keyword: Optional[str] = None,
        order: str = "mtime",
    ) -> Dict[str, Any]:
        err = self._require_auth()
        if err:
            return err
        try:
            from bilibili_api import favorite_list as fl

            order_map = {
                "mtime": fl.FavoriteListContentOrder.MTIME,
                "view": fl.FavoriteListContentOrder.VIEW,
                "pubtime": fl.FavoriteListContentOrder.PUBTIME,
            }
            data = await fl.get_video_favorite_list_content(
                media_id=int(media_id),
                page=int(page),
                keyword=keyword,
                order=order_map.get(order, fl.FavoriteListContentOrder.MTIME),
                credential=self._cred(),
            )
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "media_id": media_id, "data": data}

    async def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        actions = {
            "list_my_uploads": self.list_my_uploads,
            "list_my_drafts": self.list_my_drafts,
            "like": self.like,
            "coin": self.coin,
            "triple": self.triple,
            "favorite": self.favorite,
            "add_tag": self.add_tag,
            "delete_tag": self.delete_tag,
            "list_favorites": self.list_favorites,
            "get_favorite_content": self.get_favorite_content,
        }
        handler = actions.get(action)
        if not handler:
            return {"success": False, "message": f"Unknown action: {action}"}
        sig = inspect.signature(handler)
        valid = {k: v for k, v in kwargs.items() if k in sig.parameters}
        return await handler(**valid)
