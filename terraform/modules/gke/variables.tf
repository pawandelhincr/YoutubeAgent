variable "project_id" { type = string }
variable "region" { type = string }
variable "environment" { type = string }
variable "node_cidr" { type = string }
variable "pod_cidr" { type = string }
variable "service_cidr" { type = string }
variable "master_cidr" { type = string }
variable "github_repository" {
  type = string
  default = "pawandelhincr/YoutubeAgent"
}
