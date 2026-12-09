data "google_project" "current" {
  project_id = var.project_id
}

locals {
  apis = toset([
    "container.googleapis.com",
    "compute.googleapis.com",
    "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com",
    "storage.googleapis.com",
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
  for_each  = var.environment == "prd" ? { youtube = google_secret_manager_secret.oauth.id, facebook = google_secret_manager_secret.facebook.id } : {}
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
  attribute_condition = "assertion.repository_owner_id == '253351567' && assertion.repository_id == '1287418355' && assertion.repository == '${var.github_repository}' && assertion.ref == 'refs/heads/main' && assertion.environment == '${var.environment}'"
  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

resource "google_service_account_iam_member" "github_identity" {
  service_account_id = google_service_account.deploy.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.repository_id/1287418355"
}


resource "google_compute_network" "agent" {
  name = "youtube-agent-${var.environment}"
  auto_create_subnetworks = false
  depends_on = [google_project_service.apis]
}
resource "google_compute_subnetwork" "agent" {
  name = "youtube-agent-${var.environment}"
  region = var.region
  network = google_compute_network.agent.id
  ip_cidr_range = var.node_cidr
  private_ip_google_access = true
  secondary_ip_range {
    range_name = "pods"
    ip_cidr_range = var.pod_cidr
  }
  secondary_ip_range {
    range_name = "services"
    ip_cidr_range = var.service_cidr
  }
  log_config {
    aggregation_interval = "INTERVAL_5_SEC"
    flow_sampling = 0.5
    metadata = "INCLUDE_ALL_METADATA"
  }
}
resource "google_compute_router" "agent" {
  name = "youtube-agent-${var.environment}"
  region = var.region
  network = google_compute_network.agent.id
}
resource "google_compute_router_nat" "agent" {
  name = "youtube-agent-${var.environment}"
  router = google_compute_router.agent.name
  region = var.region
  nat_ip_allocate_option = "AUTO_ONLY"
  source_subnetwork_ip_ranges_to_nat = "LIST_OF_SUBNETWORKS"
  subnetwork {
    name = google_compute_subnetwork.agent.id
    source_ip_ranges_to_nat = ["ALL_IP_RANGES"]
  }
  log_config {
    enable = true
    filter = "ERRORS_ONLY"
  }
}
resource "google_service_account" "nodes" {
  account_id = "youtube-agent-nodes"
  depends_on = [google_project_service.apis]
}
resource "google_project_iam_member" "node_role" {
  project = var.project_id
  role = "roles/container.defaultNodeServiceAccount"
  member = "serviceAccount:${google_service_account.nodes.email}"
}
resource "google_artifact_registry_repository_iam_member" "node_reader" {
  location = var.region
  repository = google_artifact_registry_repository.agents.name
  role = "roles/artifactregistry.reader"
  member = "serviceAccount:${google_service_account.nodes.email}"
}
resource "google_project_iam_member" "deploy_viewer" {
  project = var.project_id
  role = "roles/container.clusterViewer"
  member = "serviceAccount:${google_service_account.deploy.email}"
}
resource "google_service_account_iam_member" "pod_identity" {
  service_account_id = google_service_account.runtime.name
  role = "roles/iam.workloadIdentityUser"
  member = "serviceAccount:${var.project_id}.svc.id.goog[${var.environment}/youtube-agent]"
  depends_on = [google_container_cluster.agent]
}
resource "google_container_cluster" "agent" {
  name = "youtube-agent-${var.environment}"
  location = var.environment == "prd" ? var.region : "${var.region}-a"
  node_locations = var.environment == "prd" ? ["${var.region}-a", "${var.region}-b", "${var.region}-c"] : ["${var.region}-a"]
  network = google_compute_network.agent.id
  subnetwork = google_compute_subnetwork.agent.id
  networking_mode = "VPC_NATIVE"
  remove_default_node_pool = true
  initial_node_count = 1
  deletion_protection = var.environment == "prd"
  enable_shielded_nodes = true
  enable_intranode_visibility = true
  enable_legacy_abac = false
  datapath_provider = "ADVANCED_DATAPATH"
  release_channel {
    channel = "REGULAR"
  }
  ip_allocation_policy {
    cluster_secondary_range_name = "pods"
    services_secondary_range_name = "services"
  }
  private_cluster_config {
    enable_private_nodes = true
    enable_private_endpoint = true
    master_ipv4_cidr_block = var.master_cidr
  }
  control_plane_endpoints_config {
    dns_endpoint_config {
      allow_external_traffic = true
    }
    ip_endpoints_config {
      enabled = false
    }
  }
  master_auth {
    client_certificate_config {
      issue_client_certificate = false
    }
  }
  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }
  logging_config {
    enable_components = ["SYSTEM_COMPONENTS", "WORKLOADS", "APISERVER", "SCHEDULER", "CONTROLLER_MANAGER"]
  }
  monitoring_config {
    enable_components = ["SYSTEM_COMPONENTS"]
    managed_prometheus {
      enabled = true
    }
  }
  addons_config {
    http_load_balancing {
      disabled = true
    }
    horizontal_pod_autoscaling {
      disabled = false
    }
  }
  depends_on = [google_compute_router_nat.agent, google_project_iam_member.node_role, google_project_service.apis]
}
resource "google_container_node_pool" "agent" {
  name = "agent-pool"
  location = google_container_cluster.agent.location
  cluster = google_container_cluster.agent.name
  node_count = 1
  autoscaling {
    min_node_count = 1
    max_node_count = 2
  }
  management {
    auto_repair = true
    auto_upgrade = true
  }
  node_config {
    machine_type = "e2-standard-2"
    disk_size_gb = 50
    disk_type = "pd-balanced"
    image_type = "COS_CONTAINERD"
    service_account = google_service_account.nodes.email
    oauth_scopes = ["https://www.googleapis.com/auth/cloud-platform"]
    metadata = { disable-legacy-endpoints = "true" }
    shielded_instance_config {
      enable_secure_boot = true
      enable_integrity_monitoring = true
    }
    workload_metadata_config {
      mode = "GKE_METADATA"
    }
  }
  lifecycle {
    ignore_changes = [node_count]
  }
}
resource "google_project_iam_audit_config" "storage" {
  project = var.project_id
  service = "storage.googleapis.com"
  audit_log_config { log_type = "ADMIN_READ" }
  audit_log_config { log_type = "DATA_READ" }
  audit_log_config { log_type = "DATA_WRITE" }
}
