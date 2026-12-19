variable "docker_host" {
  type = string
}

variable "port" {
  type    = number
  default = 8080
}

variable "bind_ip" {
  type    = string
  default = "127.0.0.1"
}

variable "public_url" {
  type    = string
  default = ""
}

variable "network_name" {
  type    = string
  default = "lab-05-edge-net"
}

variable "integration_proxy_name" {
  type    = string
  default = "lab-05-integration-proxy"
}

variable "prod_proxy_name" {
  type    = string
  default = "lab-05-prod-proxy"
}