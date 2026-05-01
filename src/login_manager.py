"""Bilibili login flows (powered by bilibili_api.login_v2).

Exposes a poll-based QR login suitable for async / non-interactive use, plus
password and SMS login paths that delegate to bilibili-api's helpers.

On success, every login action writes the resulting credential back into the
shared `BilibiliAuth` so all other modules pick it up immediately.
"""

import base64
import glob
import inspect
import io
import os
import tempfile
import time
import uuid
from typing import Any, Dict, Optional

from .auth import BilibiliAuth


# QR PNGs older than this (seconds) are reaped opportunistically on each
# `qr_start`. 30 minutes is far longer than Bilibili's QR token validity
# (~3 min) so we never delete a still-pending live session.
_QR_PNG_MAX_AGE_SECS = 30 * 60


class LoginManager:
    """Login coordinator. Holds in-process QR sessions by `session_id`."""

    def __init__(self, auth: BilibiliAuth):
        self.auth = auth
        # session_id -> {"login": QrCodeLogin, "png_path": Optional[str]}
        self._qr_sessions: Dict[str, Dict[str, Any]] = {}

    def _cleanup_qr_session(self, session_id: str) -> None:
        """Drop a QR session and remove its on-disk PNG + pickle if any."""
        entry = self._qr_sessions.pop(session_id, None)
        if not entry:
            return
        png_path = entry.get("png_path")
        if png_path and os.path.exists(png_path):
            try:
                os.remove(png_path)
            except OSError:
                pass
        session_data_path = entry.get("session_data_path")
        if session_data_path and os.path.exists(session_data_path):
            try:
                os.remove(session_data_path)
            except OSError:
                pass
        # bilibili-api also writes a transient `qrcode.png` to the temp dir
        # inside `generate_qrcode`. Best-effort cleanup of that too.
        shared = os.path.join(tempfile.gettempdir(), "qrcode.png")
        if os.path.exists(shared):
            try:
                os.remove(shared)
            except OSError:
                pass

    def _recover_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Recover a QR session from disk (for cross-process qr_poll / qr_wait).

        When `qr_start` runs in one CLI invocation and `qr_wait` in another,
        the in-memory session is lost. This method reads the pickled QrCodeLogin
        from /tmp/bili_qr_session_<id>.pkl and restores it.
        """
        session_data_path = os.path.join(
            tempfile.gettempdir(), f"bili_qr_session_{session_id}.pkl"
        )
        if not os.path.exists(session_data_path):
            return None
        try:
            import pickle
            with open(session_data_path, "rb") as f:
                login = pickle.load(f)
            png_path = os.path.join(
                tempfile.gettempdir(), f"bili_qr_{session_id}.png"
            )
            entry = {
                "login": login,
                "png_path": png_path if os.path.exists(png_path) else None,
                "session_data_path": session_data_path,
            }
            # Cache in memory so subsequent polls don't need to re-read
            self._qr_sessions[session_id] = entry
            return entry
        except Exception:  # noqa: BLE001
            return None

    def _reap_stale_qr_pngs(self) -> None:
        """Best-effort cleanup of stranded `bili_qr_*.png` files.

        On graceful login / timeout / logout we already remove our own PNG.
        This pass covers the case where a previous process was killed before
        cleanup ran (Ctrl-C, OOM, container kill, etc.). Runs on every
        `qr_start` so users never accumulate stale files in the temp dir.

        Cross-platform safe — uses `tempfile.gettempdir()` which resolves to
        `/tmp` on Linux/macOS and `%TEMP%` on Windows.
        """
        pattern = os.path.join(tempfile.gettempdir(), "bili_qr_*.png")
        cutoff = time.time() - _QR_PNG_MAX_AGE_SECS
        for path in glob.glob(pattern):
            try:
                if os.path.getmtime(path) < cutoff:
                    os.remove(path)
            except OSError:
                pass

    async def qr_start(self, channel: str = "web") -> Dict[str, Any]:
        """Generate a QR code and cache its session."""
        # Sweep stale PNGs left behind by previously-killed processes.
        self._reap_stale_qr_pngs()
        try:
            from bilibili_api.login_v2 import QrCodeLogin, QrCodeLoginChannel

            chan = (
                QrCodeLoginChannel.TV
                if channel.lower() == "tv"
                else QrCodeLoginChannel.WEB
            )
            login = QrCodeLogin(platform=chan)
            await login.generate_qrcode()
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        session_id = uuid.uuid4().hex

        qr_picture = login.get_qrcode_picture()
        qr_png_b64 = None
        qr_png_path = None
        try:
            if qr_picture is not None:
                # Picture.content holds binary image bytes
                content = getattr(qr_picture, "content", None)
                if content:
                    qr_png_b64 = base64.b64encode(content).decode("ascii")
                    qr_png_path = os.path.join(
                        tempfile.gettempdir(), f"bili_qr_{session_id}.png"
                    )
                    with open(qr_png_path, "wb") as f:
                        f.write(content)
        except Exception:  # noqa: BLE001
            pass

        # Persist session to disk so qr_wait can recover it across processes
        session_data_path = os.path.join(
            tempfile.gettempdir(), f"bili_qr_session_{session_id}.pkl"
        )
        try:
            import pickle
            with open(session_data_path, "wb") as f:
                pickle.dump(login, f)
        except Exception:  # noqa: BLE001
            pass

        self._qr_sessions[session_id] = {"login": login, "png_path": qr_png_path, "session_data_path": session_data_path}

        return {
            "success": True,
            "session_id": session_id,
            "channel": channel,
            "qr_terminal": getattr(login, "get_qrcode_terminal", lambda: None)(),
            "qr_png_base64": qr_png_b64,
            "qr_png_path": qr_png_path,
        }

    async def qr_poll(self, session_id: str) -> Dict[str, Any]:
        """Check a QR session's state once."""
        entry = self._qr_sessions.get(session_id)
        if entry is None:
            # Try to recover session from disk (cross-process support)
            entry = self._recover_session(session_id)
        if entry is None:
            return {"success": False, "message": f"Unknown session_id: {session_id}"}
        login = entry["login"]

        try:
            from bilibili_api.login_v2 import QrCodeLoginEvents

            state = await login.check_state()
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        state_name = state.value if hasattr(state, "value") else str(state)

        result = {"success": True, "session_id": session_id, "state": state_name}
        if state == QrCodeLoginEvents.DONE:
            cred = login.get_credential()
            self.auth.update_from_credential(cred)
            self._save_credentials_to_default_file()
            self._cleanup_qr_session(session_id)
            result["logged_in"] = True
        elif state == QrCodeLoginEvents.TIMEOUT:
            self._cleanup_qr_session(session_id)
        return result

    async def qr_wait(
        self,
        session_id: str,
        max_wait: int = 180,
        interval: int = 2,
    ) -> Dict[str, Any]:
        """Block-poll until DONE / TIMEOUT / `max_wait` elapses."""
        import asyncio
        import time

        deadline = time.time() + max_wait
        last: Dict[str, Any] = {"success": False, "message": "Did not start"}
        while time.time() < deadline:
            last = await self.qr_poll(session_id)
            if not last.get("success"):
                return last
            state = last.get("state")
            if state in ("done", "timeout"):
                return last
            await asyncio.sleep(max(1, interval))
        return {
            "success": True,
            "session_id": session_id,
            "state": "expired",
            "message": "max_wait elapsed without login",
            "last": last,
        }

    async def password_login(
        self,
        username: str,
        password: str,
        geetest_validate: Optional[str] = None,
        geetest_seccode: Optional[str] = None,
        geetest_challenge: Optional[str] = None,
        geetest_gt: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not all([geetest_validate, geetest_seccode, geetest_challenge, geetest_gt]):
            return {
                "success": False,
                "message": (
                    "Password login requires a completed Geetest (gt/challenge/"
                    "validate/seccode). Solve Geetest externally and pass all 4."
                ),
            }
        try:
            from bilibili_api.login_v2 import login_with_password
            from bilibili_api.utils.geetest import Geetest, GeetestType

            geetest = Geetest(type_=GeetestType.LOGIN)
            geetest.test_generated_result({
                "gt": geetest_gt,
                "challenge": geetest_challenge,
                "validate": geetest_validate,
                "seccode": geetest_seccode,
            })
            result = await login_with_password(username, password, geetest)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        return self._maybe_credential(result)

    async def sms_send(
        self,
        phone: str,
        country: str = "+86",
        geetest_validate: Optional[str] = None,
        geetest_seccode: Optional[str] = None,
        geetest_challenge: Optional[str] = None,
        geetest_gt: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not all([geetest_validate, geetest_seccode, geetest_challenge, geetest_gt]):
            return {
                "success": False,
                "message": "SMS send requires a completed Geetest (4 params).",
            }
        try:
            from bilibili_api.login_v2 import PhoneNumber, send_sms
            from bilibili_api.utils.geetest import Geetest, GeetestType

            geetest = Geetest(type_=GeetestType.LOGIN)
            geetest.test_generated_result({
                "gt": geetest_gt,
                "challenge": geetest_challenge,
                "validate": geetest_validate,
                "seccode": geetest_seccode,
            })
            captcha_id = await send_sms(PhoneNumber(phone, country=country), geetest)
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return {"success": True, "captcha_id": captcha_id}

    async def sms_verify(
        self,
        phone: str,
        code: str,
        captcha_id: str,
        country: str = "+86",
    ) -> Dict[str, Any]:
        try:
            from bilibili_api.login_v2 import PhoneNumber, login_with_sms

            result = await login_with_sms(
                PhoneNumber(phone, country=country), code, captcha_id
            )
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}
        return self._maybe_credential(result)

    async def verify(self) -> Dict[str, Any]:
        return await self.auth.verify()

    async def logout(self) -> Dict[str, Any]:
        # Drop any pending QR sessions and their cached images first.
        for sid in list(self._qr_sessions.keys()):
            self._cleanup_qr_session(sid)
        self.auth.clear()
        return {"success": True, "message": "Credentials cleared"}

    def _maybe_credential(self, result: Any) -> Dict[str, Any]:
        """Write a Credential-like result back into BilibiliAuth."""
        from bilibili_api import Credential

        if isinstance(result, Credential):
            self.auth.update_from_credential(result)
            self._save_credentials_to_default_file()
            return {"success": True, "logged_in": True}
        # LoginCheck: additional step needed (e.g. 2FA/SMS). Surface raw.
        return {
            "success": True,
            "logged_in": False,
            "message": "Additional verification required",
            "needs_check": True,
            "check_url": getattr(result, "check_url", None),
        }

    async def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        actions = {
            "qr_start": self.qr_start,
            "qr_poll": self.qr_poll,
            "qr_wait": self.qr_wait,
            "password_login": self.password_login,
            "sms_send": self.sms_send,
            "sms_verify": self.sms_verify,
            "verify": self.verify,
            "logout": self.logout,
        }
        handler = actions.get(action)
        if not handler:
            return {"success": False, "message": f"Unknown action: {action}"}
        sig = inspect.signature(handler)
        valid = {k: v for k, v in kwargs.items() if k in sig.parameters}
        return await handler(**valid)

    def _save_credentials_to_default_file(self) -> None:
        """Persist current credentials to ~/.hermes/bilibili-credentials.json (0600).

        Called automatically after any successful login (QR, password, SMS)
        so the credentials survive across CLI invocations (each CLI call
        starts a new process that re-reads this file).

        Delegates to self.auth.save_to_file() which handles makedirs,
        0600 permissions, and fd-handover error handling.
        """
        if not self.auth.is_authenticated:
            return
        filepath = os.path.expanduser("~/.hermes/bilibili-credentials.json")
        self.auth.save_to_file(filepath)
