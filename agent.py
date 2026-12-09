#!/usr/bin/env python3
"""
USA Job Trends YouTube Shorts Agent

1. Google Trends se USA job trend dhundhta hai
2. Short video script banata hai
3. Vertical Shorts video render karta hai
4. Aapke YouTube channel par upload karta hai
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone

from config import AUTO_UPLOAD, SCRIPTS_DIR
from script_generator import generate_script
from trends_fetcher import pick_best_job_trend
from video_creator import create_short_video
from youtube_uploader import upload_short
from facebook_uploader import upload_reel
from upload_ledger import publish_once


def run(
    *,
    dry_run: bool = False,
    no_upload: bool = False,
    privacy: str = "private",
    facebook_only: bool = False,
) -> dict:
    print("=" * 60)
    print("USA Job Trends Shorts Agent")
    print("=" * 60)

    print("\n[1/4] Google Trends se USA job trend fetch ho raha hai...")
    trend = pick_best_job_trend()
    print(f"  Trend: {trend.keyword}")
    print(f"  Score: {trend.score} | Source: {trend.source}")

    print("\n[2/4] Short video script generate ho raha hai...")
    script = generate_script(trend)
    print(f"  Title: {script.title}")

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    script_path = SCRIPTS_DIR / f"script_{timestamp}.json"
    script_path.write_text(
        json.dumps(
            {
                "trend": {
                    "keyword": trend.keyword,
                    "score": trend.score,
                    "source": trend.source,
                },
                "title": script.title,
                "description": script.description,
                "tags": script.tags,
                "narration": script.full_narration,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"  Script saved: {script_path}")

    if dry_run:
        print("\nDry run complete — video render/upload skip.")
        return {"status": "dry_run", "script_path": str(script_path)}

    if trend.source == "fallback" and not no_upload:
        raise RuntimeError("No verified trend; publishing blocked")

    print("\n[3/4] Short video render ho raha hai (1-3 min lag sakte hain)...")
    video_path = create_short_video(script, output_name=f"short_{timestamp}.mp4")
    print(f"  Video ready: {video_path}")

    result = {
        "status": "video_created",
        "video_path": str(video_path),
        "script_path": str(script_path),
        "title": script.title,
    }

    should_upload = AUTO_UPLOAD and not no_upload and not facebook_only
    errors = []
    if should_upload:
        print("\n[4/4] YouTube par upload ho raha hai...")
        try:
            url = publish_once("youtube", trend.keyword, lambda: upload_short(video_path, script, privacy_status=privacy))
            print(f"  Uploaded: {url}")
            result["status"] = "uploaded"
            result["youtube_url"] = url
        except Exception:
            errors.append("YouTube upload failed; check channel before retrying.")
    else:
        print("\n[4/4] Upload skip (AUTO_UPLOAD=false ya --no-upload).")

    if not no_upload and (facebook_only or os.getenv("FACEBOOK_AUTO_UPLOAD", "false").lower() in {"1", "true", "yes"}):
        try:
            result["facebook"] = publish_once("facebook", trend.keyword, lambda: upload_reel(video_path, script))
            print(f"  Facebook publish requested: {result['facebook']['video_id']}")
        except Exception as exc:
            errors.append(f"Facebook upload failed ({type(exc).__name__}); check Page before retrying.")
    if errors:
        result["errors"] = errors
        result["status"] = "upload_error"
    print("\nDone!")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="USA Job Trends YouTube Shorts Agent")
    parser.add_argument("--dry-run", action="store_true", help="Sirf trend + script, video nahi")
    parser.add_argument("--no-upload", action="store_true", help="Video banao, upload mat karo")
    parser.add_argument(
        "--privacy",
        choices=["public", "unlisted", "private"],
        default="private",
        help="YouTube privacy setting",
    )
    parser.add_argument("--facebook-only", action="store_true", help="Publish to Facebook only")
    args = parser.parse_args()

    try:
        result = run(dry_run=args.dry_run, no_upload=args.no_upload, privacy=args.privacy, facebook_only=args.facebook_only)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        if result.get("errors"):
            sys.exit(2)
    except FileNotFoundError as exc:
        print(f"\nSetup error: {exc}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nCancelled.")
        sys.exit(130)
    except Exception as exc:
        print(f"\nError: {type(exc).__name__}; inspect configuration and logs.", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
