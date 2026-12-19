terraform {
  required_version = ">= 1.6"

  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

provider "docker" {
  host = var.docker_host
  registry_auth {
    address  = "ghcr.io"
    username = var.registry_username
    password = var.registry_password
  }
}

module "stack" {
  source = "../../modules/stack"

  name         = "lab-05-integration"
  edge_network = var.edge_network
  image        = var.image
  db_password  = var.db_password
  app_secret   = var.app_secret
  cat_greeting = var.cat_greeting
  public_url   = var.public_url != "" ? "${trimsuffix(var.public_url, "/")}/integration/" : ""
}