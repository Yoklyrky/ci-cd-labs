variable "docker_host" {
  type = string
}

variable "port" {
  type = number
  default = 8080
}

variable "bind_ip" {
  type = string
  default = "127.0.0.1"
}

variable "public_url" {
  type = string
  default = ""
}

variable "replicas" {
  type = number
  default = 2

  validation {
condition = var.replicas >= 2
error_message = "Redundancy requires more than one replica"
  }
}

variable "name" {
  type = string
  default = "catshop"
}