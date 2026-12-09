"""Publish a local MP4 to a Facebook Page using the Reels API."""
import os
import re
from pathlib import Path
from urllib.parse import urlparse

import requests


def _response(response, phase):
    # Never log request URLs, tokens or raw API error messages.
    try:
        data = response.json()
    except ValueError:
        raise RuntimeError(f"Facebook {phase}: invalid response (HTTP {response.status_code})") from None
    if not response.ok or "error" in data:
        error = data.get("error", {})
        raise RuntimeError(f"Facebook {phase}: HTTP {response.status_code}, code {error.get('code', 'unknown')}")
    return data


def upload_reel(video_path, script):
    token = os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN", "").strip()
    page = os.getenv("FACEBOOK_PAGE_ID", "").strip()
    version = os.getenv("FACEBOOK_GRAPH_API_VERSION", "").strip()
    if not token or not page.isdigit() or not re.fullmatch(r"v\d+\.\d+", version):
        raise RuntimeError("Set FACEBOOK_PAGE_ACCESS_TOKEN, FACEBOOK_PAGE_ID and FACEBOOK_GRAPH_API_VERSION")
    path = Path(video_path)
    size = path.stat().st_size
    if not size:
        raise ValueError("Empty Facebook video")
    endpoint = f"https://graph.facebook.com/{version}/{page}/video_reels"
    auth = {"Authorization": f"Bearer {token}"}
    try:
        with requests.Session() as session:
            start = _response(session.post(endpoint, headers=auth, data={"upload_phase": "start"}, timeout=30, allow_redirects=False), "start")
            video_id = str(start["video_id"])
            url = start["upload_url"]
            parsed = urlparse(url)
            if parsed.scheme != "https" or parsed.netloc != "rupload.facebook.com":
                raise RuntimeError("Unexpected Facebook upload host")
            with path.open("rb") as body:
                uploaded = _response(session.post(url, headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size), "Content-Type": "application/octet-stream"}, data=body, timeout=(15, 300), allow_redirects=False), "transfer")
            if not uploaded.get("success"):
                raise RuntimeError("Facebook transfer not acknowledged")
            finished = _response(session.post(endpoint, headers=auth, data={"upload_phase": "finish", "video_id": video_id, "video_state": "PUBLISHED", "description": script.description, "title": script.title}, timeout=60, allow_redirects=False), "finish")
            if not finished.get("success"):
                raise RuntimeError("Facebook publish request not acknowledged")
    except requests.RequestException:
        raise RuntimeError("Facebook network error; inspect Page before retrying to avoid duplicates") from None
    return {"video_id": video_id, "status": "publish_requested", "url": f"https://www.facebook.com/reel/{video_id}"}
