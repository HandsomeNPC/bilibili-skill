"""Bilibili video publishing (powered by bilibili_api.video_uploader).

Wraps `VideoUploader` + `upload_cover`. Maintains the original action
contract (`upload` / `draft` / `schedule` / `edit`).

Notes:
- bilibili-api currently does not expose a stable "save as draft" API for
  new videos. The `draft` action delegates to `upload` and returns a
  best-effort message; for true draft/edit flows users should use Bilibili's
  web UI.
- `edit` of an already-published video typically requires re-uploading the
  source file; we accept the same params as `upload` and pass them through.
"""

import inspect
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

from .auth import BilibiliAuth


class BilibiliPublisher:
    """Wraps `bilibili_api.video_uploader.VideoUploader` for upload flows."""

    def __init__(self, auth: BilibiliAuth):
        if not auth or not auth.is_authenticated:
            raise ValueError("Valid authentication is required for publishing")
        if not auth.bili_jct:
            raise ValueError("Publishing requires bili_jct (CSRF token)")
        self.auth = auth

    def _cred(self):
        return self.auth.to_credential()

    async def _upload_impl(
        self,
        file_path: str,
        title: str,
        description: str = "",
        tags: Optional[List[str]] = None,
        category: str = "171",
        cover_path: Optional[str] = None,
        dynamic: str = "",
        no_reprint: int = 1,
        open_elec: int = 0,
        delay_time: Optional[int] = None,
        _edit_bvid: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not os.path.exists(file_path):
            return {"success": False, "message": f"File not found: {file_path}"}
        if len(title) > 80:
            return {"success": False, "message": "Title must be 80 characters or less"}

        tags = tags or ["bilibili"]
        if len(tags) > 10:
            tags = tags[:10]

        try:
            from bilibili_api.video_uploader import (
                VideoMeta,
                VideoUploader,
                VideoUploaderPage,
            )
            from bilibili_api.utils.picture import Picture

            cover = None
            if cover_path:
                if not os.path.exists(cover_path):
                    return {"success": False, "message": f"Cover not found: {cover_path}"}
                cover = Picture().from_file(cover_path)

            meta = VideoMeta(
                tid=int(category) if str(category).isdigit() else 171,
                title=title,
                desc=description or "",
                cover=cover or "",
                tags=tags,
                original=(int(no_reprint) == 1),
                no_reprint=bool(no_reprint),
                open_elec=bool(open_elec),
                dynamic=dynamic or None,
                delay_time=delay_time,
            )

            page = VideoUploaderPage(
                path=file_path, title=title, description=description or ""
            )
            uploader = VideoUploader(
                pages=[page], meta=meta, credential=self._cred()
            )
            # Bug 2: When editing, set existing_bvid so the uploader targets
            # the existing video rather than creating a new submission.
            if _edit_bvid:
                uploader.existing_bvid = _edit_bvid
            result = await uploader.start()
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        return {
            "success": True,
            "bvid": result.get("bvid") if isinstance(result, dict) else None,
            "aid": result.get("aid") if isinstance(result, dict) else None,
            "raw": result,
        }

    async def upload(
        self,
        file_path: str,
        title: str,
        description: str = "",
        tags: Optional[List[str]] = None,
        category: str = "171",
        cover_path: Optional[str] = None,
        dynamic: str = "",
        no_reprint: int = 1,
        open_elec: int = 0,
    ) -> Dict[str, Any]:
        return await self._upload_impl(
            file_path=file_path,
            title=title,
            description=description,
            tags=tags,
            category=category,
            cover_path=cover_path,
            dynamic=dynamic,
            no_reprint=no_reprint,
            open_elec=open_elec,
        )

    async def draft(
        self,
        file_path: str,
        title: str,
        description: str = "",
        tags: Optional[List[str]] = None,
        category: str = "171",
        cover_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        # bilibili-api does not currently expose a stable "save as draft"
        # surface — uploading delegates to the regular submit path. Surface a
        # warning so callers know nothing magic happened.
        result = await self._upload_impl(
            file_path=file_path,
            title=title,
            description=description,
            tags=tags,
            category=category,
            cover_path=cover_path,
        )
        if result.get("success"):
            result["note"] = (
                "draft: bilibili-api uses the standard upload pipeline; "
                "to actually save as draft, manage via the Bilibili creator UI."
            )
        return result

    async def schedule(
        self,
        file_path: str,
        title: str,
        schedule_time: str,
        description: str = "",
        tags: Optional[List[str]] = None,
        category: str = "171",
        cover_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        try:
            # Bug 9: Python 3.9's fromisoformat doesn't accept 'Z' suffix.
            # Normalize by replacing Z with +00:00.
            normalized = schedule_time.replace("Z", "+00:00")
            ts = int(datetime.fromisoformat(normalized).timestamp())
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": f"Invalid schedule_time: {e}"}
        return await self._upload_impl(
            file_path=file_path,
            title=title,
            description=description,
            tags=tags,
            category=category,
            cover_path=cover_path,
            delay_time=ts,
        )

    async def edit(
        self,
        bvid: str,
        file_path: Optional[str] = None,
        title: Optional[str] = None,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
        cover_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        # The library's editing flow re-uses VideoUploader with a bvid set.
        # It still requires a source file (or use existing parts). We return
        # an explicit message if file_path is not provided.
        if not bvid:
            return {"success": False, "message": "edit requires a bvid parameter"}
        if not file_path:
            return {
                "success": False,
                "message": (
                    "edit currently requires file_path (re-upload the source). "
                    "Pure metadata edit is not supported by this skill."
                ),
            }
        # Bug 2 fix: pass bvid through so VideoUploader edits the existing
        # video instead of creating a new one.
        # Bug 8 fix: never use bvid as fallback title — require explicit title.
        if not title:
            return {
                "success": False,
                "message": "edit requires an explicit title (bvid is not a valid title).",
            }
        return await self._upload_impl(
            file_path=file_path,
            title=title,
            description=description or "",
            tags=tags,
            category="171",
            cover_path=cover_path,
            # Pass bvid so the uploader targets the existing video
            _edit_bvid=bvid,
        )

    async def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        actions = {
            "upload": self.upload,
            "draft": self.draft,
            "schedule": self.schedule,
            "edit": self.edit,
        }
        handler = actions.get(action)
        if not handler:
            return {"success": False, "message": f"Unknown action: {action}"}
        sig = inspect.signature(handler)
        valid = {k: v for k, v in kwargs.items() if k in sig.parameters}
        return await handler(**valid)
