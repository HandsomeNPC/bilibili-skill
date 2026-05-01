"""Credential container for the Bilibili All-in-One skill.

This module centralizes Bilibili session credentials. All API calls run
through `bilibili-api-python`, so `BilibiliAuth` mainly acts as:

- the single source of truth for sessdata / bili_jct / buvid3 / dedeuserid
  / ac_time_value across the process
- a factory for `bilibili_api.Credential` instances (`to_credential()`)
- an optional persistence layer (`.credentials.json`, 0600)

Credential resolution order (highest priority first):
1. Explicit constructor parameters
2. Explicit `credential_file` (JSON)
3. Persisted `.credentials.json` (only when `persist=True`)
4. Environment variables (`BILIBILI_SESSDATA`, `BILIBILI_BILI_JCT`,
   `BILIBILI_BUVID3`, `BILIBILI_DEDEUSERID`, `BILIBILI_AC_TIME_VALUE`)
"""

import json
import os
from typing import Optional, Dict, Any


DEFAULT_CREDENTIAL_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    ".credentials.json",
)


class BilibiliAuth:
    """Credential container + `bilibili_api.Credential` factory."""

    def __init__(
        self,
        sessdata: Optional[str] = None,
        bili_jct: Optional[str] = None,
        buvid3: Optional[str] = None,
        dedeuserid: Optional[str] = None,
        ac_time_value: Optional[str] = None,
        credential_file: Optional[str] = None,
        persist: Optional[bool] = None,
    ):
        if persist is None:
            persist = os.environ.get("BILIBILI_PERSIST", "").lower() in (
                "1", "true", "yes",
            )
        self._persist = persist
        self._credential_path = credential_file or DEFAULT_CREDENTIAL_FILE

        # Initialize attributes before any file loading
        self.sessdata = sessdata
        self.bili_jct = bili_jct
        self.buvid3 = buvid3
        self.dedeuserid = dedeuserid
        self.ac_time_value = ac_time_value

        # Load from file only if it exists — missing file should NOT block
        # the fallback to env vars below (Bug 6 fix)
        if credential_file and os.path.exists(credential_file):
            self._load_from_file(credential_file)
        elif self._persist and os.path.exists(DEFAULT_CREDENTIAL_FILE):
            self._load_from_file(DEFAULT_CREDENTIAL_FILE)

        if not self.sessdata:
            self.sessdata = os.environ.get("BILIBILI_SESSDATA", "") or None
        if not self.bili_jct:
            self.bili_jct = os.environ.get("BILIBILI_BILI_JCT", "") or None
        if not self.buvid3:
            self.buvid3 = os.environ.get("BILIBILI_BUVID3", "") or None
        if not self.dedeuserid:
            self.dedeuserid = os.environ.get("BILIBILI_DEDEUSERID", "") or None
        if not self.ac_time_value:
            self.ac_time_value = os.environ.get("BILIBILI_AC_TIME_VALUE", "") or None

        if self._persist and self.is_authenticated:
            self.save_to_file(self._credential_path)

    def _load_from_file(self, filepath: str) -> None:
        with open(filepath, "r", encoding="utf-8") as f:
            cred = json.load(f)
        self.sessdata = cred.get("sessdata") or self.sessdata
        self.bili_jct = cred.get("bili_jct") or self.bili_jct
        self.buvid3 = cred.get("buvid3") or self.buvid3
        self.dedeuserid = cred.get("dedeuserid") or self.dedeuserid
        self.ac_time_value = cred.get("ac_time_value") or self.ac_time_value

    @property
    def is_authenticated(self) -> bool:
        """True when at least `sessdata` is present.

        Write operations additionally require `bili_jct`; modules needing it
        must check for themselves.
        """
        return bool(self.sessdata)

    @property
    def has_csrf(self) -> bool:
        """True when both `sessdata` and `bili_jct` are present."""
        return bool(self.sessdata and self.bili_jct)

    def to_credential(self):
        """Construct a `bilibili_api.Credential` from the current fields.

        Built fresh on every call so the returned object always reflects
        the latest state (e.g. after `update_from_credential`).
        """
        from bilibili_api import Credential  # lazy import

        return Credential(
            sessdata=self.sessdata or None,
            bili_jct=self.bili_jct or None,
            buvid3=self.buvid3 or None,
            dedeuserid=self.dedeuserid or None,
            ac_time_value=self.ac_time_value or None,
        )

    def update_from_credential(self, cred) -> None:
        """Overwrite in-memory fields from a `bilibili_api.Credential`.

        Called by the login module after a successful auth flow so the rest
        of the process immediately sees the new credentials. Respects the
        `persist` flag and saves to disk if enabled.
        """
        def _get(obj, name):
            return getattr(obj, name, None) or None

        self.sessdata = _get(cred, "sessdata") or self.sessdata
        self.bili_jct = _get(cred, "bili_jct") or self.bili_jct
        self.buvid3 = _get(cred, "buvid3") or self.buvid3
        self.dedeuserid = _get(cred, "dedeuserid") or self.dedeuserid
        self.ac_time_value = _get(cred, "ac_time_value") or self.ac_time_value

        if self._persist and self.is_authenticated:
            self.save_to_file(self._credential_path)

    def clear(self) -> None:
        """Drop all credentials in-memory. Also removes the persisted file
        if persistence is enabled."""
        self.sessdata = None
        self.bili_jct = None
        self.buvid3 = None
        self.dedeuserid = None
        self.ac_time_value = None
        if self._persist:
            self.clear_persisted()

    async def verify(self) -> Dict[str, Any]:
        """Verify credentials by calling the self-info API."""
        if not self.is_authenticated:
            return {"success": False, "message": "No credentials provided"}

        try:
            from bilibili_api.user import get_self_info

            info = await get_self_info(self.to_credential())
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": f"Verify failed: {e}"}

        return {
            "success": True,
            "uid": info.get("mid"),
            "username": info.get("uname"),
            "vip_type": info.get("vipType"),
            "level": info.get("level_info", {}).get("current_level"),
        }

    @property
    def persist(self) -> bool:
        return self._persist

    @persist.setter
    def persist(self, value: bool) -> None:
        self._persist = value
        if value and self.is_authenticated:
            self.save_to_file(self._credential_path)
        elif not value and os.path.exists(self._credential_path):
            os.remove(self._credential_path)

    def clear_persisted(self) -> None:
        if os.path.exists(self._credential_path):
            os.remove(self._credential_path)

    def save_to_file(self, filepath: Optional[str] = None) -> None:
        """Save credentials with 0600 permissions."""
        filepath = filepath or self._credential_path
        cred = {
            "sessdata": self.sessdata,
            "bili_jct": self.bili_jct,
            "buvid3": self.buvid3,
            "dedeuserid": self.dedeuserid,
            "ac_time_value": self.ac_time_value,
        }
        os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)

        fd = os.open(filepath, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        f = None
        try:
            f = os.fdopen(fd, "w", encoding="utf-8")
            json.dump(cred, f, indent=2)
        except Exception:
            if f is None:
                os.close(fd)
            raise
        finally:
            if f is not None:
                f.close()
