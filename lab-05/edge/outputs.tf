output "edge_network" {
  value = docker_network.edge.name
}

output "url" {
  value = var.public_url != "" ? trimsuffix(var.public_url, "/") : "http://${var.bind_ip}:${var.port}"
}