variable "docker_host" {
  type = string
}

variable "public_url" {
  type    = string
  default = ""
}

variable "edge_network" {
  type    = string
  default = "lab-05-edge-net"
}

variable "image" {
  type = string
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

variable "registry_username" {
  type = string
}

variable "registry_password" {
  type      = string
  sensitive = true
}