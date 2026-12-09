#!/usr/bin/env bash
set -euo pipefail
: "${PROJECT_ID:?Set PROJECT_ID}" "${REGION:?Set REGION}" "${IMAGE:?Set IMAGE}" "${RUNTIME_SA:?Set RUNTIME_SA}" "${LEDGER_BUCKET:?Set LEDGER_BUCKET}"
gcloud run jobs deploy youtube-agent --project "$PROJECT_ID" --region "$REGION" \
  --image "$IMAGE" --service-account "$RUNTIME_SA" --tasks 1 --parallelism 1 \
  --cpu 2 --memory 2Gi --task-timeout 900s --max-retries 0 \
  --set-env-vars "AUTO_UPLOAD=false,FACEBOOK_AUTO_UPLOAD=false,ALLOW_INTERACTIVE_OAUTH=false,UPLOAD_LEDGER_BUCKET=$LEDGER_BUCKET,YOUTUBE_TOKEN=/secrets/youtube/token.json" \
  --set-secrets "/secrets/youtube/token.json=youtube-oauth-token:latest" \
  --args=--no-upload
