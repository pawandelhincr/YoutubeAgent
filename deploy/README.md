# GKE application bootstrap
Use a trusted admin with access to the appropriate GCP project. Install gcloud, kubectl and gke-gcloud-auth-plugin. Use Terraform outputs for runtime SA, deploy SA and ledger bucket. Build and scan an initial image with the existing CI checks, push only an approved image to the environment registry and record its digest. Do not bootstrap a vulnerable image.
Set ENV=dev or prd, PROJECT, LOCATION, RUNTIME_SA, DEPLOY_SA, LEDGER_BUCKET and IMAGE_DIGEST (full registry URI with @sha256:...). Then:
    gcloud container clusters get-credentials "youtube-agent-$ENV" --project "$PROJECT" --location "$LOCATION" --dns-endpoint
    sed -e "s|RUNTIME_SA|$RUNTIME_SA|g" -e "s|DEPLOY_SA|$DEPLOY_SA|g" "k8s/$ENV/bootstrap.yaml" | kubectl apply -f -
    sed -e "s|IMAGE_DIGEST|$IMAGE_DIGEST|g" -e "s|LEDGER_BUCKET|$LEDGER_BUCKET|g" "k8s/$ENV/cronjob.yaml" | kubectl apply -f -
    kubectl -n "$ENV" create job --from=cronjob/youtube-agent agent-test
    kubectl -n "$ENV" logs -f job/agent-test
Both CronJobs suspended and uploads disabled. No public Service or Ingress needed. Egress is allowed for external trend/TTS/API calls; ingress denied. DEV runtime has no access to publishing secrets.
PRD publishing: create Secret Manager versions outside Terraform. An admin must explicitly configure application secret retrieval (see below), set real Page ID/API version, change args and upload flags, and validate before unsuspending. Never commit token values. CI changes only image, not scheduling or secrets.
