output "github_actions_variables" {
  value = {
    GCP_PROJECT_ID             = var.project_id
    GCP_REGION                 = var.region
    GCP_WIF_PROVIDER           = google_iam_workload_identity_pool_provider.github.name
    GCP_DEPLOY_SERVICE_ACCOUNT = google_service_account.deploy.email
  }
}

output "image_repository" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/agents/youtube-agent"
}

output "ledger_bucket" {
  value = google_storage_bucket.ledger.name
}

output "cloud_run_job" {
  value = local.deploy_job ? google_cloud_run_v2_job.agent[0].name : null
}
