terraform {
  required_version = ">= 1.9.0"

  # In production, replace local backend with GCS/S3 so CI runners share state
  backend "local" {
    path = "terraform.tfstate"
  }

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

resource "random_id" "suffix" {
  byte_length = 3
}

resource "google_project" "main" {
  name            = var.project_name
  project_id      = "${var.project_name}-${random_id.suffix.hex}"
  org_id          = var.org_id
  billing_account = var.billing_account
}

resource "google_project_service" "compute" {
  project            = google_project.main.project_id
  service            = "compute.googleapis.com"
  disable_on_destroy = false
}