variable "name" {
  type = string
}

variable "edge_network" {
  type = string
}

variable "image" {
  type = string
  validation {
    condition     = can(regex("@sha256:[0-9a-f]{64}$", var.image))
    error_message = "image must be pinned by immutable @sha256 digest."
  }
}

variable "app_port" {
  type    = number
  default = 8080
}

variable "replicas" {
  type    = number
  default = 2

  validation {
    condition     = var.replicas >= 2
    error_message = "Redundancy requires more than one replica"
  }
}

variable "db_password" {
  type      = string
  sensitive = true
}

variable "app_secret" {
  type      = string
  sensitive = true
}

variable "cat_greeting" {
  type = string
}

variable "public_url" {
  type    = string
  default = ""
}