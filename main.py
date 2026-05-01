"""Bilibili All-in-One Skill — Main Entry Point.

A comprehensive Bilibili toolkit (powered by bilibili-api-python) that
integrates:
- Hot/trending video monitoring
- Video downloading
- Video watching & stats tracking
- Subtitle downloading & processing
- Video playback & danmaku
- Video uploading & publishing
- Login (QR / password / SMS)
- Own video & favorite-folder management
- Comment operations & creator-side comment management
- Private message operations
- Creator data / analytics
"""

import asyncio
import json
import os
import sys
from typing import Any, Dict, Optional

from src.auth import BilibiliAuth
from src.hot_monitor import HotMonitor
from src.downloader import BilibiliDownloader
from src.watcher import BilibiliWatcher
from src.subtitle import SubtitleDownloader
from src.player import BilibiliPlayer
from src.publisher import BilibiliPublisher
from src.login_manager import LoginManager
from src.video_manager import VideoManager
from src.comment_ops import CommentOps
from src.message_ops import MessageOps
from src.data_ops import DataOps


class BilibiliAllInOne:
    """Unified interface for all Bilibili skill capabilities."""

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
        self.auth = BilibiliAuth(
            sessdata=sessdata,
            bili_jct=bili_jct,
            buvid3=buvid3,
            dedeuserid=dedeuserid,
            ac_time_value=ac_time_value,
            credential_file=credential_file,
            persist=persist,
        )

        # Read-friendly modules (auth optional)
        self.hot_monitor = HotMonitor(auth=self.auth)
        self.downloader = BilibiliDownloader(auth=self.auth)
        self.watcher = BilibiliWatcher(auth=self.auth)
        self.player = BilibiliPlayer(auth=self.auth)
        self.subtitle = SubtitleDownloader(
            auth=self.auth,
            downloader=self.downloader,
            player=self.player,
        )

        # Auth-required modules — always instantiated; each action validates
        # auth itself and returns a structured error if credentials are absent.
        self.login = LoginManager(auth=self.auth)
        self.video_manager = VideoManager(auth=self.auth)
        self.comment_ops = CommentOps(auth=self.auth)
        self.message_ops = MessageOps(auth=self.auth)
        self.data_ops = DataOps(auth=self.auth)

        # Publisher is the only module that hard-requires auth at construction
        # (matches the legacy behavior). Lazy-init to avoid raising for users
        # of read-only modules.
        self._publisher: Optional[BilibiliPublisher] = None

    @property
    def publisher(self) -> BilibiliPublisher:
        if self._publisher is None:
            self._publisher = BilibiliPublisher(auth=self.auth)
        return self._publisher

    async def execute(self, skill_name: str, action: str, **kwargs) -> Dict[str, Any]:
        skill_map = {
            # Hot monitor
            "bilibili_hot_monitor": lambda: self.hot_monitor,
            "hot_monitor": lambda: self.hot_monitor,
            "hot": lambda: self.hot_monitor,

            # Downloader
            "bilibili_downloader": lambda: self.downloader,
            "downloader": lambda: self.downloader,
            "download": lambda: self.downloader,

            # Watcher
            "bilibili_watcher": lambda: self.watcher,
            "watcher": lambda: self.watcher,
            "watch": lambda: self.watcher,

            # Subtitle
            "bilibili_subtitle": lambda: self.subtitle,
            "subtitle": lambda: self.subtitle,

            # Player
            "bilibili_player": lambda: self.player,
            "player": lambda: self.player,
            "play": lambda: self.player,

            # Publisher
            "bilibili_publisher": lambda: self.publisher,
            "publisher": lambda: self.publisher,
            "publish": lambda: self.publisher,

            # Login
            "bilibili_login": lambda: self.login,
            "login": lambda: self.login,

            # Video manager
            "bilibili_video_manager": lambda: self.video_manager,
            "video_manager": lambda: self.video_manager,
            "video_mgr": lambda: self.video_manager,

            # Comment ops
            "bilibili_comment_ops": lambda: self.comment_ops,
            "comment_ops": lambda: self.comment_ops,
            "comment": lambda: self.comment_ops,

            # Message ops
            "bilibili_message_ops": lambda: self.message_ops,
            "message_ops": lambda: self.message_ops,
            "message": lambda: self.message_ops,
            "dm": lambda: self.message_ops,

            # Data ops
            "bilibili_data_ops": lambda: self.data_ops,
            "data_ops": lambda: self.data_ops,
            "data": lambda: self.data_ops,
            "analytics": lambda: self.data_ops,
        }

        skill_factory = skill_map.get(skill_name)
        if not skill_factory:
            return {
                "success": False,
                "message": f"Unknown skill: {skill_name}. Available: {sorted(skill_map.keys())}",
            }

        try:
            skill = skill_factory()
        except Exception as e:  # noqa: BLE001
            return {"success": False, "message": str(e)}

        return await skill.execute(action=action, **kwargs)


async def main():
    """CLI entry point for testing."""
    if len(sys.argv) < 3:
        print("Usage: python main.py <skill_name> <action> [params_json]")
        print()
        print("Skills:")
        print("  hot_monitor    - Monitor hot/trending videos")
        print("  downloader     - Download videos")
        print("  watcher        - Watch and track video stats")
        print("  subtitle       - Download / convert / merge subtitles")
        print("  player         - Get playback URLs and danmaku")
        print("  publisher      - Upload and publish videos")
        print("  login          - QR / password / SMS login")
        print("  video_manager  - Manage own uploads / favorites / interactions")
        print("  comment_ops    - List / send / pin / delete / manage comments")
        print("  message_ops    - Private messages and notifications")
        print("  data_ops       - Creator center data & analytics")
        print()
        print("Examples:")
        print('  python main.py hot_monitor get_hot \'{"page_size": 5}\'')
        print('  python main.py login qr_start \'{"channel": "web"}\'')
        print('  python main.py video_manager list_my_uploads \'{"status": "pubed"}\'')
        print('  python main.py comment_ops list \'{"url": "BV1xx411c7mD"}\'')
        print('  python main.py message_ops list_sessions \'{"session_type": "dm"}\'')
        print('  python main.py data_ops overview \'{"period": "week"}\'')
        return

    skill_name = sys.argv[1]
    action = sys.argv[2]
    params_raw = sys.argv[3] if len(sys.argv) > 3 else "{}"
    try:
        params = json.loads(params_raw)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in arguments: {e}")
        print(f"  Raw input: {params_raw}")
        print(f"  Expected format: '{{\"key\": \"value\"}}'")
        sys.exit(1)

    # Auto-load credentials from ~/.hermes/bilibili-credentials.json if it exists
    cred_file = os.path.expanduser("~/.hermes/bilibili-credentials.json")
    credential_file = cred_file if os.path.exists(cred_file) else None

    app = BilibiliAllInOne(credential_file=credential_file)
    result = await app.execute(skill_name=skill_name, action=action, **params)
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    asyncio.run(main())
