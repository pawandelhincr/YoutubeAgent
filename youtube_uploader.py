"""Upload video to YouTube using OAuth2."""

from __future__ import annotations

from pathlib import Path
import os

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from config import DEFAULT_TAGS, YOUTUBE_CATEGORY_ID, YOUTUBE_CLIENT_SECRETS, YOUTUBE_TOKEN
from script_generator import VideoScript

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def _get_authenticated_service():
    creds = None
    token_path = Path(YOUTUBE_TOKEN)
    secrets_path = Path(YOUTUBE_CLIENT_SECRETS)

    if not token_path.exists() and not secrets_path.exists():
        raise FileNotFoundError(
            f"YouTube credentials missing: {secrets_path}\n"
            "Google Cloud Console se OAuth client JSON download karein."
        )

    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if os.getenv('ALLOW_INTERACTIVE_OAUTH', 'false').lower() != 'true':
                raise RuntimeError('OAuth token missing or invalid; authorize locally first')
            flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), SCOPES)
            creds = flow.run_local_server(port=0)
        if os.getenv("ALLOW_INTERACTIVE_OAUTH", "false").lower() == "true":
            fd = os.open(token_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w") as handle:
                handle.write(creds.to_json())

    return build("youtube", "v3", credentials=creds)


def upload_short(
    video_path: Path,
    script: VideoScript,
    privacy_status: str = "private",
) -> str:
    youtube = _get_authenticated_service()

    body = {
        "snippet": {
            "title": script.title,
            "description": script.description,
            "tags": list(dict.fromkeys([*script.tags, *DEFAULT_TAGS]))[:500],
            "categoryId": YOUTUBE_CATEGORY_ID,
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(
        str(video_path),
        mimetype="video/mp4",
        resumable=True,
        chunksize=1024 * 1024,
    )

    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            progress = int(status.progress() * 100)
            print(f"Upload progress: {progress}%")

    video_id = response["id"]
    return f"https://www.youtube.com/shorts/{video_id}"
