terraform {
  required_version = ">= 1.6"

  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

resource "docker_network" "internal" {
  name = "${var.name}-net"
}

resource "docker_volume" "db" {
  name = "${var.name}-db-data"
}

resource "docker_image" "postgres" {
  name         = "postgres:16-alpine"
  keep_locally = true
}

resource "docker_image" "nginx" {
  name         = "nginx:1.27-alpine"
  keep_locally = true
}

resource "docker_image" "app" {
  name         = var.image
  keep_locally = true
}

resource "docker_container" "db" {
  name  = "${var.name}-db"
  image = docker_image.postgres.image_id

  networks_advanced {
    name = docker_network.internal.name
  }

  volumes {
    volume_name    = docker_volume.db.name
    container_path = "/var/lib/postgresql/data"
  }

  env = [
    "POSTGRES_DB=catshop",
    "POSTGRES_USER=catshop",
    "POSTGRES_PASSWORD=${var.db_password}",
  ]
}

resource "docker_container" "app" {
  count = var.replicas

  name     = "${var.name}-app-${count.index}"
  hostname = "${var.name}-app-${count.index}"
  image    = docker_image.app.image_id

  depends_on = [docker_container.db]

  networks_advanced {
    name = docker_network.internal.name
  }

  env = [
    "POSTGRES_PASSWORD=${var.db_password}",
    "DATABASE_URL=postgresql://catshop:${var.db_password}@${docker_container.db.name}:5432/catshop",
    "APP_SECRET=${var.app_secret}",
    "CAT_GREETING=${var.cat_greeting}",
    "APP_ENV=${var.name}",
    "IMAGE_DIGEST=${split("@", var.image)[1]}",
  ]
}

resource "docker_container" "proxy" {
  name  = "${var.name}-proxy"
  image = docker_image.nginx.image_id

  depends_on = [docker_container.app]

  networks_advanced {
    name = docker_network.internal.name
  }

  networks_advanced {
    name = var.edge_network
  }

  upload {
    file = "/etc/nginx/conf.d/default.conf"
    content = templatefile("${path.module}/nginx.conf.tftpl", {
      backends = docker_container.app[*].name
      app_port = var.app_port
    })
  }
}