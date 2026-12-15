variable "project_name" {
  type        = string
  default     = "dagger-demo-platform"
  description = "Display name for the GCP project"
}

variable "org_id" {
  type        = string
  description = "GCP Organization ID"
}

variable "billing_account" {
  type        = string
  description = "GCP Billing Account ID"
}