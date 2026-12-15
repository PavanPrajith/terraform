terraform {
  required_version = ">= 1.9.0"

  backend "local" {
    path = "terraform.tfstate"
  }

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }
}

# Read outputs from the base layer
data "terraform_remote_state" "base" {
  backend = "local"
  config = {
    path = "${path.module}/../base/terraform.tfstate"
  }
}

resource "google_compute_network" "vpc" {
  name                    = "layer0-core-vpc"
  project                 = data.terraform_remote_state.base.outputs.project_id
  auto_create_subnetworks = false
}

resource "google_compute_subnetwork" "primary" {
  name          = "layer0-primary-subnet"
  ip_cidr_range = "10.10.0.0/24"
  region        = var.region
  project       = data.terraform_remote_state.base.outputs.project_id
  network       = google_compute_network.vpc.id
}

resource "google_storage_bucket" "artifacts" {
  name                        = "${data.terraform_remote_state.base.outputs.project_id}-artifacts"
  location                    = var.region
  project                     = data.terraform_remote_state.base.outputs.project_id
  uniform_bucket_level_access = true
}