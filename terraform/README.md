# GCP infrastructure (Terraform)

Use an existing billing-enabled GCP project. Install Terraform >=1.6, gcloud and Docker. The bootstrap operator needs permission to enable APIs, create resources, assign IAM and act as the scheduler/runtime identities. Enable serviceusage.googleapis.com before Terraform if needed. Never put tokens in tfvars or Terraform state.

## Bootstrap
From repository root:

    gcloud auth login
    gcloud auth application-default login
    cd terraform
    cp terraform.tfvars.example terraform.tfvars
    # Edit project_id; leave agent_image unset
    terraform init
    terraform fmt -recursive
    terraform validate
    terraform plan -out=bootstrap.tfplan
    terraform apply bootstrap.tfplan

The first apply creates APIs, identities, bucket, registry, empty secret containers and GitHub federation. It intentionally does not create a job until a real image exists.

## Build image and create job
From repository root (replace PROJECT_ID):

    PROJECT_ID=YOUR-GCP-PROJECT-ID
    REGION=asia-south1
    IMAGE="$REGION-docker.pkg.dev/$PROJECT_ID/agents/youtube-agent:bootstrap"
    gcloud auth configure-docker "$REGION-docker.pkg.dev"
    docker buildx build --platform linux/amd64 -t "$IMAGE" --push .
    cd terraform
    # Set agent_image to the exact IMAGE in terraform.tfvars
    terraform plan -out=job.tfplan
    terraform apply job.tfplan
    gcloud run jobs execute youtube-agent --project "$PROJECT_ID" --region "$REGION" --wait

Uploads off, scheduler paused. Check Cloud Logging. Cloud Run storage is ephemeral. No API keys are required for the dry/no-upload test. The agent requires live verified trend data; unofficial trends or TTS may fail.

## Secrets and enable publishing
Generate YouTube OAuth token locally following deploy/README.md. Store secret values outside Terraform:

    gcloud secrets versions add youtube-oauth-token --project "$PROJECT_ID" --data-file=/secure/path/token.json
    gcloud secrets versions add facebook-page-token --project "$PROJECT_ID" --data-file=/secure/path/facebook-token.txt

Enable flags only after valid secrets exist. Supply Facebook Page ID and supported API version. YouTube defaults private. Facebook enabled means real public Page publish requests. Apply again; manually execute and inspect channels before setting scheduler_enabled=true. Default schedule 19:00 IST daily; change as desired. No automatic retries. Do not delete pending ledger records without reconciling against the destination platform.

## GitHub Actions
Run terraform output -json github_actions_variables. Copy four values to Settings > Secrets and variables > Actions > Variables. Create GitHub environment production; restrict deployment to main and configure approval if supported. Federation condition requires exact repository, main ref and production environment. No downloaded service-account key. CI updates only the existing job's image. Terraform deliberately ignores image drift after creation, so it does not roll back CI deployments.

## State and operations
Local state for initial bootstrap; keep it backed up and private, or migrate to a separately provisioned restricted GCS backend before team usage. Never commit .tfvars or state. Secret payloads are not managed in Terraform. Job deletion protection and non-empty ledger bucket protection intentionally prevent accidental destruction. Review plans before apply. No budget limit is created. Monitor billing. Provider version lock file should be committed after terraform init.

Security remediation: Registry uses regional Cloud KMS CMEK with 90-day rotation; KMS key destruction is protected. Ledger access logs go to a separate private bucket with 90-day lifecycle. The log destination itself is not configured to log to itself (avoid recursive access logs); any residual policy finding must be reviewed rather than bypassed. GitHub trust is restricted to immutable owner ID 253351567 and repository ID 1287418355 as well as main/production. Changing repository requires updating these IDs. KMS and log storage incur additional charges. Existing registry encryption cannot be changed in place; review any replacement plan before applying.
