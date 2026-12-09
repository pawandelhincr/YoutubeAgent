variable "project_id" {
  type = string
}

variable "region" {
  type    = string
  default = "asia-south1"
}

variable "github_repository" {
  type    = string
  default = "pawandelhincr/YoutubeAgent"
}

variable "agent_image" {
  description = "Existing linux/amd64 image in this project's Artifact Registry. Leave null for bootstrap."
  type        = string
  default     = null
}

variable "enable_youtube_upload" {
  type    = bool
  default = false
}

variable "youtube_privacy" {
  type    = string
  default = "private"
  validation {
    condition     = contains(["private", "unlisted", "public"], var.youtube_privacy)
    error_message = "Choose private, unlisted or public."
  }
}

variable "enable_facebook_upload" {
  type    = bool
  default = false
}

variable "facebook_page_id" {
  type    = string
  default = ""
}

variable "facebook_graph_api_version" {
  type    = string
  default = ""
}

variable "scheduler_enabled" {
  type    = bool
  default = false
}

variable "schedule" {
  type    = string
  default = "0 19 * * *"
}

variable "time_zone" {
  type    = string
  default = "Asia/Kolkata"
}
