output "proxy_name" {
  value = docker_container.proxy.name
}

output "url" {
  value = var.public_url
}