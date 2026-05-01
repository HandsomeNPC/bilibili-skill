"""Comment operations (powered by bilibili_api.comment + creative_center).

Covers listing, sending, replying, liking, hating, pinning, deleting,
reporting, plus the creator-facing comment management panel.
"""

import inspect
from typing import Any, Dict, List, Optional, Union

from .auth import BilibiliAuth
from .utils import resolve_oid_and_type


_ORDER_MAP = {"time": "TIME", "like": "LIKE"}
_MANAGE_ORDER_MAP = {"recently": "RECENTLY", "like": "LIKE", "reply": "REPLY"}


class CommentOps:
    """Wraps `bilibili_api.comment` and `creative_center` comment endpoints."""

    def __init__(self, auth: BilibiliAuth):
        self.auth = auth

    def _cred(self):
        return self.auth.to_credential() if self.auth else None

    def _require_csrf(self) -> Optional[Dict[str, Any]]:
        if not self.auth or not self.auth.has_csrf:
            return {"success": False, "message": "Authentication with bili_jct required"}
        return None

    async def list(
        self,
        oid: Optional[Union[int, str]] = None,
        url: Optional[str] = None,
        resource_type: str = "video",
        page: int = 1,
        order: str = "time",
    ) -> Dict[str, Any]:
        target = url if url is not None else oid
        if target is None:
            return {"success": False, "message": "Provide oid or url"}
        try:
            from bilibili_api import comment as cmt

            real_oid, rtype = resolve_oid_and_type(target, resource_type)
            order_enum = getattr(cmt.OrderType, _ORDER_MAP.get(order, "TIME"))
            data = await cmt.get_comments(
                oid=real_oid, type_=rtype, page_index=int(page),
                order=order_enum, credential=self._cred(),
            )
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "oid": real_oid, "data": data}

    async def list_replies(
        self,
        rpid: int,
        oid: Optional[Union[int, str]] = None,
        url: Optional[str] = None,
        resource_type: str = "video",
        page: int = 1,
        page_size: int = 10,
    ) -> Dict[str, Any]:
        target = url if url is not None else oid
        if target is None:
            return {"success": False, "message": "Provide oid or url"}
        try:
            from bilibili_api.comment import Comment

            real_oid, rtype = resolve_oid_and_type(target, resource_type)
            c = Comment(
                oid=real_oid, type_=rtype, rpid=int(rpid), credential=self._cred()
            )
            data = await c.get_sub_comments(page_index=int(page), page_size=int(page_size))
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "rpid": rpid, "data": data}

    async def send(
        self,
        text: str,
        oid: Optional[Union[int, str]] = None,
        url: Optional[str] = None,
        resource_type: str = "video",
        root: Optional[int] = None,
        parent: Optional[int] = None,
    ) -> Dict[str, Any]:
        err = self._require_csrf()
        if err:
            return err
        target = url if url is not None else oid
        if target is None:
            return {"success": False, "message": "Provide oid or url"}
        try:
            from bilibili_api import comment as cmt

            real_oid, rtype = resolve_oid_and_type(target, resource_type)
            data = await cmt.send_comment(
                text=text,
                oid=real_oid,
                type_=rtype,
                root=int(root) if root is not None else None,
                parent=int(parent) if parent is not None else None,
                credential=self._cred(),
            )
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "oid": real_oid, "data": data}

    async def like(
        self,
        rpid: int,
        oid: Optional[Union[int, str]] = None,
        url: Optional[str] = None,
        resource_type: str = "video",
        status: bool = True,
    ) -> Dict[str, Any]:
        err = self._require_csrf()
        if err:
            return err
        target = url if url is not None else oid
        if target is None:
            return {"success": False, "message": "Either url or oid must be provided"}
        try:
            from bilibili_api.comment import Comment

            real_oid, rtype = resolve_oid_and_type(target, resource_type)
            c = Comment(oid=real_oid, type_=rtype, rpid=int(rpid), credential=self._cred())
            data = await c.like(status=bool(status))
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def hate(
        self,
        rpid: int,
        oid: Optional[Union[int, str]] = None,
        url: Optional[str] = None,
        resource_type: str = "video",
        status: bool = True,
    ) -> Dict[str, Any]:
        err = self._require_csrf()
        if err:
            return err
        target = url if url is not None else oid
        if target is None:
            return {"success": False, "message": "Either url or oid must be provided"}
        try:
            from bilibili_api.comment import Comment

            real_oid, rtype = resolve_oid_and_type(target, resource_type)
            c = Comment(oid=real_oid, type_=rtype, rpid=int(rpid), credential=self._cred())
            data = await c.hate(status=bool(status))
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def pin(
        self,
        rpid: int,
        oid: Optional[Union[int, str]] = None,
        url: Optional[str] = None,
        resource_type: str = "video",
        status: bool = True,
    ) -> Dict[str, Any]:
        err = self._require_csrf()
        if err:
            return err
        target = url if url is not None else oid
        if target is None:
            return {"success": False, "message": "Either url or oid must be provided"}
        try:
            from bilibili_api.comment import Comment

            real_oid, rtype = resolve_oid_and_type(target, resource_type)
            c = Comment(oid=real_oid, type_=rtype, rpid=int(rpid), credential=self._cred())
            data = await c.pin(status=bool(status))
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def delete(
        self,
        rpid: int,
        oid: Optional[Union[int, str]] = None,
        url: Optional[str] = None,
        resource_type: str = "video",
    ) -> Dict[str, Any]:
        err = self._require_csrf()
        if err:
            return err
        target = url if url is not None else oid
        if target is None:
            return {"success": False, "message": "Either url or oid must be provided"}
        try:
            from bilibili_api.comment import Comment

            real_oid, rtype = resolve_oid_and_type(target, resource_type)
            c = Comment(oid=real_oid, type_=rtype, rpid=int(rpid), credential=self._cred())
            data = await c.delete()
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def report(
        self,
        rpid: int,
        reason: str,
        oid: Optional[Union[int, str]] = None,
        url: Optional[str] = None,
        resource_type: str = "video",
        content: Optional[str] = None,
    ) -> Dict[str, Any]:
        err = self._require_csrf()
        if err:
            return err
        target = url if url is not None else oid
        if target is None:
            return {"success": False, "message": "Either url or oid must be provided"}
        try:
            from bilibili_api.comment import Comment, ReportReason

            reason_enum = getattr(ReportReason, reason.upper(), ReportReason.OTHER)
            real_oid, rtype = resolve_oid_and_type(target, resource_type)
            c = Comment(oid=real_oid, type_=rtype, rpid=int(rpid), credential=self._cred())
            data = await c.report(report_reason=reason_enum, content=content)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def manage_list(
        self,
        keyword: Optional[str] = None,
        oid: Optional[int] = None,
        archive_type: str = "video",
        order: str = "recently",
        pn: int = 1,
        ps: int = 10,
    ) -> Dict[str, Any]:
        if not self.auth or not self.auth.is_authenticated:
            return {"success": False, "message": "Authentication required"}
        try:
            from bilibili_api import creative_center as cc

            archive_map = {
                "video": cc.ArchiveType.VIDEO,
                "article": cc.ArchiveType.ARTICLE,
                "audio": cc.ArchiveType.AUDIO,
            }
            order_enum = getattr(cc.CommentManagerOrder, _MANAGE_ORDER_MAP.get(order, "RECENTLY"))
            data = await cc.get_comments(
                self._cred(),
                oid=int(oid) if oid is not None else None,
                keyword=keyword,
                archive_type=archive_map.get(archive_type, cc.ArchiveType.VIDEO),
                order=order_enum,
                pn=int(pn), ps=int(ps),
            )
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def manage_delete(
        self,
        oid: Union[int, List[int]],
        rpid: Union[int, List[int]],
        archive_type: str = "video",
    ) -> Dict[str, Any]:
        err = self._require_csrf()
        if err:
            return err
        try:
            from bilibili_api import creative_center as cc

            archive_map = {
                "video": cc.ArchiveType.VIDEO,
                "article": cc.ArchiveType.ARTICLE,
                "audio": cc.ArchiveType.AUDIO,
            }
            data = await cc.del_comments(
                self._cred(),
                oid=oid,
                rpid=rpid,
                archive_type=archive_map.get(archive_type, cc.ArchiveType.VIDEO),
            )
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        actions = {
            "list": self.list,
            "list_replies": self.list_replies,
            "send": self.send,
            "like": self.like,
            "hate": self.hate,
            "pin": self.pin,
            "delete": self.delete,
            "report": self.report,
            "manage_list": self.manage_list,
            "manage_delete": self.manage_delete,
        }
        handler = actions.get(action)
        if not handler:
            return {"success": False, "message": f"Unknown action: {action}"}
        sig = inspect.signature(handler)
        valid = {k: v for k, v in kwargs.items() if k in sig.parameters}
        return await handler(**valid)
