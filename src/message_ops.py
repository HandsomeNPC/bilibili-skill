"""Private message operations (powered by bilibili_api.session)."""

import inspect
import os
from typing import Any, Dict, Optional

from .auth import BilibiliAuth
from .utils import extract_bvid


_SESSION_TYPE_MAP = {
    "dm": 1,
    "notify": 2,
    "fans": 3,
    "all": 4,
}


class MessageOps:
    """Wraps `bilibili_api.session` for DM / notification operations."""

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

    async def list_sessions(self, session_type: str = "all") -> Dict[str, Any]:
        err = self._require_auth()
        if err:
            return err
        try:
            from bilibili_api import session as ss

            data = await ss.get_sessions(
                self._cred(),
                session_type=_SESSION_TYPE_MAP.get(session_type, 4),
            )
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def session_messages(
        self, talker_id: int, session_type: str = "dm", begin_seqno: int = 0
    ) -> Dict[str, Any]:
        err = self._require_auth()
        if err:
            return err
        try:
            from bilibili_api import session as ss

            data = await ss.fetch_session_msgs(
                talker_id=int(talker_id),
                credential=self._cred(),
                session_type=_SESSION_TYPE_MAP.get(session_type, 1),
                begin_seqno=int(begin_seqno),
            )
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "talker_id": talker_id, "data": data}

    async def session_detail(
        self, talker_id: int, session_type: str = "dm"
    ) -> Dict[str, Any]:
        err = self._require_auth()
        if err:
            return err
        try:
            from bilibili_api import session as ss

            data = await ss.get_session_detail(
                self._cred(),
                talker_id=int(talker_id),
                session_type=_SESSION_TYPE_MAP.get(session_type, 1),
            )
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def send(
        self,
        receiver_id: int,
        text: Optional[str] = None,
        image_path: Optional[str] = None,
        bvid: Optional[str] = None,
    ) -> Dict[str, Any]:
        err = self._require_csrf()
        if err:
            return err
        try:
            from bilibili_api import session as ss
            from bilibili_api.utils.picture import Picture

            if text is not None:
                data = await ss.send_msg(
                    credential=self._cred(),
                    receiver_id=int(receiver_id),
                    msg_type=ss.EventType.TEXT,
                    content=text,
                )
            elif image_path:
                if not os.path.exists(image_path):
                    return {"success": False, "message": f"Image not found: {image_path}"}
                pic = Picture().from_file(image_path)
                data = await ss.send_msg(
                    credential=self._cred(),
                    receiver_id=int(receiver_id),
                    msg_type=ss.EventType.PICTURE,
                    content=pic,
                )
            elif bvid:
                # Library's SHARE_VIDEO path expects a JSON-like content; current
                # send_msg only supports TEXT / PICTURE. Fall back to sending the
                # URL as plain text.
                url = f"https://www.bilibili.com/video/{extract_bvid(bvid) or bvid}"
                data = await ss.send_msg(
                    credential=self._cred(),
                    receiver_id=int(receiver_id),
                    msg_type=ss.EventType.TEXT,
                    content=url,
                )
            else:
                return {"success": False, "message": "Provide text, image_path, or bvid"}
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "receiver_id": receiver_id, "data": data}

    async def unread(self) -> Dict[str, Any]:
        err = self._require_auth()
        if err:
            return err
        try:
            from bilibili_api import session as ss

            data = await ss.get_unread_messages(self._cred())
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def notifications_replies(
        self, last_reply_id: Optional[int] = None, reply_time: Optional[int] = None
    ) -> Dict[str, Any]:
        err = self._require_auth()
        if err:
            return err
        try:
            from bilibili_api import session as ss

            data = await ss.get_replies(
                credential=self._cred(),
                last_reply_id=last_reply_id,
                reply_time=reply_time,
            )
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def notifications_at(
        self,
        last_uid: Optional[int] = None,
        at_time: Optional[int] = None,
        last_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        err = self._require_auth()
        if err:
            return err
        try:
            from bilibili_api import session as ss

            data = await ss.get_at(
                credential=self._cred(),
                last_uid=last_uid,
                at_time=at_time,
                last_id=last_id,
            )
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def notifications_likes(
        self, last_id: Optional[int] = None, like_time: Optional[int] = None
    ) -> Dict[str, Any]:
        err = self._require_auth()
        if err:
            return err
        try:
            from bilibili_api import session as ss

            data = await ss.get_likes(
                credential=self._cred(), last_id=last_id, like_time=like_time
            )
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "data": data}

    async def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        actions = {
            "list_sessions": self.list_sessions,
            "session_messages": self.session_messages,
            "session_detail": self.session_detail,
            "send": self.send,
            "unread": self.unread,
            "notifications_replies": self.notifications_replies,
            "notifications_at": self.notifications_at,
            "notifications_likes": self.notifications_likes,
        }
        handler = actions.get(action)
        if not handler:
            return {"success": False, "message": f"Unknown action: {action}"}
        sig = inspect.signature(handler)
        valid = {k: v for k, v in kwargs.items() if k in sig.parameters}
        return await handler(**valid)
