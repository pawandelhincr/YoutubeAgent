terraform {
  required_version = ">= 1.6, < 2.0"
  required_providers {
    google = {
      source = "hashicorp/google"
      version = ">= 6.49.2, < 7.0"
    }
    google-beta = {
      source = "hashicorp/google-beta"
      version = ">= 6.49.2, < 7.0"
    }
  }
}
provider "google" {
  project = var.project_id
  region = var.region
}
provider "google-beta" {
  project = var.project_id
  region = var.region
}
variable "project_id" { type = string }
variable "region" {
  type = string
  default = "asia-south1"
}
module "gke" {
  source = "../../modules/gke"
  project_id = var.project_id
  region = var.region
  environment = "dev"
  node_cidr = "10.10.0.0/20"
  pod_cidr = "10.11.0.0/16"
  service_cidr = "10.12.0.0/20"
  master_cidr = "172.16.10.0/28"
}
output "github_actions_variables" { value = module.gke.github_actions_variables }
output "runtime_service_account" { value = module.gke.runtime_service_account }
output "ledger_bucket" { value = module.gke.ledger_bucket }
