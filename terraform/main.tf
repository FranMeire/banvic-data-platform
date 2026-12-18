terraform {
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.35"
    }
  }
}

provider "kubernetes" {
  config_path = "~/.kube/config"
}

resource "kubernetes_namespace" "banvic" {
  metadata { name = var.namespace }
}

resource "kubernetes_secret" "postgres_credentials" {
  metadata {
    name      = "banvic-postgres-secret"
    namespace = kubernetes_namespace.banvic.metadata[0].name
  }
  data = {
    POSTGRES_DB              = var.postgres_db
    POSTGRES_USER            = var.postgres_user
    POSTGRES_PASSWORD        = var.postgres_password
    TARGET_POSTGRES_HOST     = "banvic-postgres"
    TARGET_POSTGRES_PORT     = "5432"
    TARGET_POSTGRES_DATABASE = var.postgres_db
    TARGET_POSTGRES_USER     = var.postgres_user
    TARGET_POSTGRES_PASSWORD = var.postgres_password
  }
}

resource "kubernetes_deployment" "postgres" {
  metadata {
    name      = "banvic-postgres"
    namespace = kubernetes_namespace.banvic.metadata[0].name
  }
  spec {
    replicas = 1
    selector { match_labels = { app = "banvic-postgres" } }
    template {
      metadata { labels = { app = "banvic-postgres" } }
      spec {
        container {
          name  = "postgres"
          image = "postgres:15-alpine"
          port { container_port = 5432 }
          env_from {
            secret_ref { name = kubernetes_secret.postgres_credentials.metadata[0].name }
          }
        }
      }
    }
  }
}

resource "kubernetes_service" "postgres" {
  metadata {
    name      = "banvic-postgres"
    namespace = kubernetes_namespace.banvic.metadata[0].name
  }
  spec {
    selector = { app = "banvic-postgres" }
    port {
      port        = 5432
      target_port = 5432
    }
  }
}

resource "kubernetes_deployment" "airflow" {
  metadata {
    name      = "banvic-airflow"
    namespace = kubernetes_namespace.banvic.metadata[0].name
  }
  spec {
    replicas = 1
    selector { match_labels = { app = "banvic-airflow" } }
    template {
      metadata { labels = { app = "banvic-airflow" } }
      spec {
        container {
          name              = "airflow"
          image             = "banvic-airflow:1.0"
          image_pull_policy = "Never"
          command           = ["/bin/bash", "-c", "airflow standalone"]
          port { container_port = 8080 }
          env {
            name  = "AIRFLOW__CORE__LOAD_EXAMPLES"
            value = "False"
          }
          env {
            name  = "AIRFLOW__WEBSERVER__ENABLE_PROXY_FIX"
            value = "True"
          }
          env {
            name  = "AIRFLOW__WEBSERVER__WTF_CSRF_ENABLED"
            value = "False"
          }
          env_from {
            secret_ref { name = kubernetes_secret.postgres_credentials.metadata[0].name }
          }
          volume_mount {
            name       = "project-vol"
            mount_path = "/opt/airflow/dags"
            sub_path   = "airflow/dags"
          }
          volume_mount {
            name       = "project-vol"
            mount_path = "/opt/airflow/data"
            sub_path   = "data"
          }
        }
        volume {
          name = "project-vol"
          host_path {
            path = "/banvic-project"
            type = "Directory"
          }
        }
      }
    }
  }
}

resource "kubernetes_service" "airflow" {
  metadata {
    name      = "banvic-airflow"
    namespace = kubernetes_namespace.banvic.metadata[0].name
  }
  spec {
    selector = { app = "banvic-airflow" }
    port {
      port        = 8080
      target_port = 8080
    }
  }
}
