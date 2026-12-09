output "github_actions_variables" {
  value = {
    GCP_PROJECT_ID = var.project_id
    GCP_REGION = var.region
    GKE_CLUSTER = google_container_cluster.agent.name
    GKE_LOCATION = google_container_cluster.agent.location
    GCP_WIF_PROVIDER = google_iam_workload_identity_pool_provider.github.name
    GCP_DEPLOY_SERVICE_ACCOUNT = google_service_account.deploy.email
  }
}
output "runtime_service_account" { value = google_service_account.runtime.email }
output "ledger_bucket" { value = google_storage_bucket.ledger.name }
