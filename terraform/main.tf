data "google_project" "current" {
  project_id = var.project_id
}

locals {
  deploy_job = var.agent_image != null
  apis = toset([
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com",
    "storage.googleapis.com",
    "cloudscheduler.googleapis.com",
    "iam.googleapis.com",
    "iamcredentials.googleapis.com",
    "sts.googleapis.com",
    "cloudresourcemanager.googleapis.com",
    "logging.googleapis.com",
    "cloudkms.googleapis.com",
    "youtube.googleapis.com"
  ])
}

resource "google_project_service" "apis" {
  for_each           = local.apis
  service            = each.value
  disable_on_destroy = false
}

resource "google_kms_key_ring" "registry" {
  name       = "youtube-agent-registry"
  location   = var.region
  depends_on = [google_project_service.apis]
}

resource "google_kms_crypto_key" "registry" {
  name            = "artifact-encryption"
  key_ring        = google_kms_key_ring.registry.id
  rotation_period = "7776000s"
  lifecycle {
    prevent_destroy = true
  }
}

resource "google_project_service_identity" "artifact" {
  provider = google-beta
  project  = var.project_id
  service  = "artifactregistry.googleapis.com"
  depends_on = [google_project_service.apis]
}

resource "google_kms_crypto_key_iam_member" "artifact" {
  crypto_key_id = google_kms_crypto_key.registry.id
  role          = "roles/cloudkms.cryptoKeyEncrypterDecrypter"
  member        = "serviceAccount:${google_project_service_identity.artifact.email}"
}

resource "google_artifact_registry_repository" "agents" {
  location      = var.region
  repository_id = "agents"
  format        = "DOCKER"
  kms_key_name  = google_kms_crypto_key.registry.id
  depends_on    = [google_kms_crypto_key_iam_member.artifact]
}

resource "google_storage_bucket" "access_logs" {
  name                        = "${var.project_id}-youtube-agent-access-logs"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  versioning {
    enabled = true
  }
  lifecycle_rule {
    condition {
      age = 90
    }
    action {
      type = "Delete"
    }
  }
  depends_on = [google_project_service.apis]
}

resource "google_storage_bucket_iam_member" "log_writer" {
  bucket = google_storage_bucket.access_logs.name
  role   = "roles/storage.objectCreator"
  member = "group:cloud-storage-analytics@google.com"
}

resource "google_storage_bucket" "ledger" {
  name                        = "${var.project_id}-youtube-agent-ledger"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  versioning {
    enabled = true
  }
  logging {
    log_bucket        = google_storage_bucket.access_logs.name
    log_object_prefix = "ledger"
  }
  depends_on = [google_storage_bucket_iam_member.log_writer]
}

resource "google_service_account" "runtime" {
  account_id   = "youtube-agent-runtime"
  display_name = "YouTube Agent runtime"
  depends_on   = [google_project_service.apis]
}

resource "google_service_account" "deploy" {
  account_id   = "youtube-agent-deploy"
  display_name = "GitHub deployment identity"
  depends_on   = [google_project_service.apis]
}

resource "google_service_account" "scheduler" {
  account_id   = "youtube-agent-scheduler"
  display_name = "Scheduler job invoker"
  depends_on   = [google_project_service.apis]
}

resource "google_storage_bucket_iam_member" "runtime_ledger" {
  bucket = google_storage_bucket.ledger.name
  role   = "roles/storage.objectUser"
  member = "serviceAccount:${google_service_account.runtime.email}"
}

resource "google_secret_manager_secret" "oauth" {
  secret_id = "youtube-oauth-token"
  replication {
    auto {}
  }
  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret" "facebook" {
  secret_id = "facebook-page-token"
  replication {
    auto {}
  }
  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret_iam_member" "runtime_secrets" {
  for_each  = { youtube = google_secret_manager_secret.oauth.id, facebook = google_secret_manager_secret.facebook.id }
  secret_id = each.value
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.runtime.email}"
}

resource "google_artifact_registry_repository_iam_member" "deploy_writer" {
  location   = google_artifact_registry_repository.agents.location
  repository = google_artifact_registry_repository.agents.name
  role       = "roles/artifactregistry.writer"
  member     = "serviceAccount:${google_service_account.deploy.email}"
}

resource "google_service_account_iam_member" "deploy_act_as_runtime" {
  service_account_id = google_service_account.runtime.name
  role               = "roles/iam.serviceAccountUser"
  member             = "serviceAccount:${google_service_account.deploy.email}"
}

resource "google_iam_workload_identity_pool" "github" {
  workload_identity_pool_id = "youtube-agent-github"
  display_name              = "YouTube Agent GitHub"
  depends_on                = [google_project_service.apis]
}

resource "google_iam_workload_identity_pool_provider" "github" {
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "github"
  display_name                       = "GitHub Actions"
  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.repository" = "assertion.repository"
    "attribute.ref"        = "assertion.ref"
    "attribute.repository_id" = "assertion.repository_id"
    "attribute.repository_owner_id" = "assertion.repository_owner_id"
  }
  attribute_condition = "assertion.repository_owner_id == '253351567' && assertion.repository_id == '1287418355' && assertion.repository == '${var.github_repository}' && assertion.ref == 'refs/heads/main' && assertion.environment == 'production'"
  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

resource "google_service_account_iam_member" "github_identity" {
  service_account_id = google_service_account.deploy.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.repository_id/1287418355"
}

resource "google_cloud_run_v2_job" "agent" {
  count    = local.deploy_job ? 1 : 0
  name     = "youtube-agent"
  location = var.region
  deletion_protection = true

  template {
    task_count  = 1
    parallelism = 1
    template {
      service_account = google_service_account.runtime.email
      timeout         = "900s"
      max_retries     = 0
      containers {
        image = var.agent_image
        args  = ["--privacy", var.youtube_privacy]
        resources {
          limits = {
            cpu    = "2"
            memory = "2Gi"
          }
        }
        env {
          name  = "AUTO_UPLOAD"
          value = tostring(var.enable_youtube_upload)
        }
        env {
          name  = "FACEBOOK_AUTO_UPLOAD"
          value = tostring(var.enable_facebook_upload)
        }
        env {
          name  = "ALLOW_INTERACTIVE_OAUTH"
          value = "false"
        }
        env {
          name  = "UPLOAD_LEDGER_BUCKET"
          value = google_storage_bucket.ledger.name
        }
        env {
          name  = "FACEBOOK_PAGE_ID"
          value = var.facebook_page_id
        }
        env {
          name  = "FACEBOOK_GRAPH_API_VERSION"
          value = var.facebook_graph_api_version
        }
        dynamic "env" {
          for_each = var.enable_youtube_upload ? [1] : []
          content {
            name  = "YOUTUBE_TOKEN"
            value = "/secrets/youtube/token.json"
          }
        }
        dynamic "env" {
          for_each = var.enable_facebook_upload ? [1] : []
          content {
            name = "FACEBOOK_PAGE_ACCESS_TOKEN"
            value_source {
              secret_key_ref {
                secret  = google_secret_manager_secret.facebook.secret_id
                version = "latest"
              }
            }
          }
        }
        dynamic "volume_mounts" {
          for_each = var.enable_youtube_upload ? [1] : []
          content {
            name       = "youtube-token"
            mount_path = "/secrets/youtube"
          }
        }
      }
      dynamic "volumes" {
        for_each = var.enable_youtube_upload ? [1] : []
        content {
          name = "youtube-token"
          secret {
            secret = google_secret_manager_secret.oauth.secret_id
            items {
              version = "latest"
              path    = "token.json"
            }
          }
        }
      }
    }
  }

  lifecycle {
    ignore_changes = [template[0].template[0].containers[0].image]
    precondition {
      condition = !var.enable_facebook_upload || (can(regex("^[0-9]+$", var.facebook_page_id)) && can(regex("^v[0-9]+[.][0-9]+$", var.facebook_graph_api_version)))
      error_message = "Facebook upload needs a numeric Page ID and supported Graph API version."
    }
  }
  depends_on = [google_secret_manager_secret_iam_member.runtime_secrets, google_storage_bucket_iam_member.runtime_ledger]
}

resource "google_cloud_run_v2_job_iam_member" "deploy" {
  count    = local.deploy_job ? 1 : 0
  project  = var.project_id
  location = var.region
  name     = google_cloud_run_v2_job.agent[0].name
  role     = "roles/run.developer"
  member   = "serviceAccount:${google_service_account.deploy.email}"
}

resource "google_cloud_run_v2_job_iam_member" "invoke" {
  count    = local.deploy_job ? 1 : 0
  project  = var.project_id
  location = var.region
  name     = google_cloud_run_v2_job.agent[0].name
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.scheduler.email}"
}

resource "google_cloud_scheduler_job" "daily" {
  count       = local.deploy_job ? 1 : 0
  name        = "youtube-agent-daily"
  region      = var.region
  schedule    = var.schedule
  time_zone   = var.time_zone
  paused      = !var.scheduler_enabled
  http_target {
    uri         = "https://run.googleapis.com/v2/projects/${var.project_id}/locations/${var.region}/jobs/${google_cloud_run_v2_job.agent[0].name}:run"
    http_method = "POST"
    headers     = { "Content-Type" = "application/json" }
    body        = base64encode("{}")
    oauth_token {
      service_account_email = google_service_account.scheduler.email
      scope                 = "https://www.googleapis.com/auth/cloud-platform"
    }
  }
  retry_config {
    retry_count = 0
  }
  depends_on = [google_cloud_run_v2_job_iam_member.invoke]
}
