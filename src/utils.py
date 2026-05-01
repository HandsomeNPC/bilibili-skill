"""Shared utility functions for the Bilibili All-in-One skill.

All API calls are delegated to the bilibili-api-python library.
This module only retains pure helper functions (URL parsing, formatting,
filename sanitization, etc.) and a few constant lookup tables that map
human-friendly keys (e.g. quality names, category names) to the numeric
identifiers used by Bilibili.
"""

import re
import os
from typing import Optional, Dict, Any
from urllib.parse import urlparse


# Video quality mapping (human label -> Bilibili `qn` value)
QUALITY_MAP = {
    "360p": 16,
    "480p": 32,
    "720p": 64,
    "1080p": 80,
    "1080p+": 112,
    "1080p60": 116,
    "4k": 120,
    "hdr": 125,
    "dolby": 126,
    "8k": 127,
}

# Category TID mapping
CATEGORY_TID = {
    "all": 0,
    "anime": 1,
    "music": 3,
    "dance": 129,
    "game": 4,
    "tech": 188,
    "life": 160,
    "food": 211,
    "car": 223,
    "fashion": 155,
    "entertainment": 5,
    "movie": 23,
    "tv": 11,
}

# Default headers
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://www.bilibili.com",
    "Origin": "https://www.bilibili.com",
}


def extract_bvid(url_or_bvid: str) -> Optional[str]:
    """Extract BV ID from a Bilibili URL or return it directly if already a BV ID.

    Args:
        url_or_bvid: Bilibili video URL or BV number.

    Returns:
        The extracted BV ID, or None if extraction fails.
    """
    if not url_or_bvid:
        return None

    # Already a BV ID
    bv_match = re.match(r"^(BV[a-zA-Z0-9]+)$", url_or_bvid.strip())
    if bv_match:
        return bv_match.group(1)

    # Extract from URL
    patterns = [
        r"bilibili\.com/video/(BV[a-zA-Z0-9]+)",
        r"b23\.tv/(BV[a-zA-Z0-9]+)",
        r"bilibili\.com/bangumi/play/(BV[a-zA-Z0-9]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, url_or_bvid)
        if match:
            return match.group(1)

    return None


def extract_aid(url_or_aid: str) -> Optional[int]:
    """Extract AV ID from a Bilibili URL or return it directly.

    Args:
        url_or_aid: Bilibili video URL or AV number.

    Returns:
        The extracted AV ID as integer, or None if extraction fails.
    """
    if not url_or_aid:
        return None

    # Already an AV ID
    av_match = re.match(r"^av(\d+)$", url_or_aid.strip(), re.IGNORECASE)
    if av_match:
        return int(av_match.group(1))

    # Extract from URL
    match = re.search(r"bilibili\.com/video/av(\d+)", url_or_aid)
    if match:
        return int(match.group(1))

    return None


def format_duration(seconds: int) -> str:
    """Format duration in seconds to a human-readable string.

    Args:
        seconds: Duration in seconds.

    Returns:
        Formatted duration string (e.g., '1:23:45' or '12:34').
    """
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def format_number(num: int) -> str:
    """Format a large number to a human-readable string.

    Args:
        num: The number to format.

    Returns:
        Formatted number string (e.g., '1.2万', '3.4亿').
    """
    if num >= 100_000_000:
        return f"{num / 100_000_000:.1f}亿"
    if num >= 10_000:
        return f"{num / 10_000:.1f}万"
    return str(num)


def ensure_dir(directory: str) -> str:
    """Ensure a directory exists, creating it if necessary.

    Args:
        directory: Path to the directory.

    Returns:
        The absolute path to the directory.
    """
    abs_path = os.path.abspath(directory)
    os.makedirs(abs_path, exist_ok=True)
    return abs_path


def sanitize_filename(filename: str) -> str:
    """Sanitize a string for use as a filename.

    Args:
        filename: The original filename.

    Returns:
        Sanitized filename safe for all operating systems.
    """
    # Remove or replace invalid characters
    invalid_chars = r'[<>:"/\\|?*\x00-\x1f]'
    sanitized = re.sub(invalid_chars, "_", filename)
    # Remove trailing dots and spaces
    sanitized = sanitized.strip(". ")
    # Limit length
    if len(sanitized) > 200:
        sanitized = sanitized[:200]
    return sanitized or "untitled"


def generate_wbi_sign(*args, **kwargs):
    """Deprecated.

    WBI signing is now handled internally by bilibili-api-python. This stub
    raises to flag any stale call site; remove the call and rely on the
    library instead.
    """
    raise NotImplementedError(
        "generate_wbi_sign is deprecated — WBI signing is handled by "
        "bilibili-api-python internally."
    )


def parse_video_url(url: str) -> Dict[str, Any]:
    """Parse a video URL and extract platform and identifier.

    Args:
        url: Video URL (supports Bilibili).

    Returns:
        Dict with 'platform' and 'id' keys.
    """
    parsed = urlparse(url)
    host = parsed.hostname or ""

    if "bilibili.com" in host or "b23.tv" in host:
        bvid = extract_bvid(url)
        aid = extract_aid(url)
        return {
            "platform": "bilibili",
            "bvid": bvid,
            "aid": aid,
            "url": url,
        }

    return {"platform": "unknown", "url": url}


def resolve_video(url_or_bvid: str, credential=None):
    """Resolve a URL / BV / av into a bilibili_api.video.Video instance.

    Imported lazily so modules that don't need bilibili-api (e.g. plain
    subtitle format conversion) can be loaded without requiring the library.

    Args:
        url_or_bvid: Bilibili video URL, BV number, or av number.
        credential: Optional bilibili_api.Credential.

    Returns:
        bilibili_api.video.Video instance.

    Raises:
        ValueError: If the input cannot be parsed into a BV/AV id.
    """
    from bilibili_api.video import Video

    bvid = extract_bvid(url_or_bvid)
    if bvid:
        return Video(bvid=bvid, credential=credential)
    aid = extract_aid(url_or_bvid)
    if aid:
        return Video(aid=aid, credential=credential)
    raise ValueError(f"Cannot resolve bvid/aid from: {url_or_bvid!r}")


def resolve_oid_and_type(url_or_id: str, resource_type: str = "video"):
    """Resolve a URL/BV/av/raw id + resource_type string into (oid, CommentResourceType).

    For video resources the oid is the aid. For non-video resources the caller
    must already provide a numeric oid.

    Args:
        url_or_id: Either a video URL/BV/av, or a raw numeric oid string/int for
            non-video resource types.
        resource_type: One of 'video', 'article', 'dynamic', 'dynamic_draw',
            'audio', 'audio_list', 'cheese', 'manga'.

    Returns:
        (oid: int, type_: CommentResourceType)
    """
    from bilibili_api.comment import CommentResourceType
    from bilibili_api.video import Video

    type_map = {
        "video": CommentResourceType.VIDEO,
        "article": CommentResourceType.ARTICLE,
        "dynamic": CommentResourceType.DYNAMIC,
        "dynamic_draw": CommentResourceType.DYNAMIC_DRAW,
        "audio": CommentResourceType.AUDIO,
        "audio_list": CommentResourceType.AUDIO_LIST,
        "cheese": CommentResourceType.CHEESE,
        "manga": CommentResourceType.MANGA,
    }
    rtype = type_map.get(resource_type.lower())
    if rtype is None:
        raise ValueError(f"Unknown resource_type: {resource_type}")

    if rtype == CommentResourceType.VIDEO:
        bvid = extract_bvid(str(url_or_id))
        aid = extract_aid(str(url_or_id))
        if aid is None and bvid is None:
            # Maybe it's already a raw aid string / int
            try:
                return int(url_or_id), rtype
            except (TypeError, ValueError):
                raise ValueError(f"Cannot resolve video aid from: {url_or_id!r}")
        if aid is None:
            aid = Video(bvid=bvid).get_aid()
        return int(aid), rtype

    # Non-video: expect a numeric oid
    try:
        return int(url_or_id), rtype
    except (TypeError, ValueError):
        raise ValueError(
            f"resource_type={resource_type} requires a numeric oid; got {url_or_id!r}"
        )
