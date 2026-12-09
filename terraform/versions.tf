terraform {
  required_version = ">= 1.6, < 2.0"
  required_providers {
    google-beta = {
      source = "hashicorp/google-beta"
      version = "~> 6.0"
    }
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

provider "google-beta" {
  project = var.project_id
  region = var.region
}
