# --- Lambda environment variables ---

variable "gitlab_target_url" {
  description = "Base URL of the target GitLab instance (e.g. http://<ip>)"
  type        = string
}

variable "gitlab_target_token" {
  description = "Private token with API access on the target GitLab instance"
  type        = string
  sensitive   = true
}

variable "gitlab_target_project_id" {
  description = "Project ID on the target GitLab where issues are mirrored"
  type        = string
}

variable "gitlab_signing_secret" {
  description = "Secret token used to validate incoming webhooks from the source GitLab"
  type        = string
  sensitive   = true
}
