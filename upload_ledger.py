"""Fail-closed durable per-platform topic claims. Never retry ambiguous uploads."""
import hashlib
import json
import os
from pathlib import Path
from datetime import datetime, timezone


def publish_once(platform, topic, publish):
    normalized = " ".join(topic.casefold().split())
    day = datetime.now(timezone.utc).date().isoformat()
    key = hashlib.sha256(f"{platform}:{day}:{normalized}".encode()).hexdigest()
    bucket = os.getenv("UPLOAD_LEDGER_BUCKET")
    pending = json.dumps({"status": "pending", "platform": platform, "topic": normalized})
    if bucket:
        from google.cloud import storage
        from google.api_core.exceptions import PreconditionFailed
        blob = storage.Client().bucket(bucket).blob(f"claims/{key}.json")
        try:
            blob.upload_from_string(pending, content_type="application/json", if_generation_match=0)
        except PreconditionFailed:
            raise RuntimeError("Existing claim; reconcile before any retry") from None
        def finish(value):
            blob.reload()
            blob.upload_from_string(json.dumps({"status": "complete", "result": value}), content_type="application/json", if_generation_match=blob.generation)
    else:
        if os.getenv("CLOUD_RUN_JOB") or os.getenv("REQUIRE_DURABLE_LEDGER") == "true":
            raise RuntimeError("Cloud upload requires UPLOAD_LEDGER_BUCKET")
        directory = Path(os.getenv("OUTPUT_DIR", "output")) / "claims"
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{key}.json"
        with path.open("x") as handle:
            handle.write(pending)
        def finish(value):
            path.write_text(json.dumps({"status": "complete", "result": value}))
    value = publish()
    finish(value)
    return value
