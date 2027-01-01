# -----------------------------------------------------------------------------
# App na Azure: o MESMO container da AWS, agora em Azure Container Apps.
# Container Apps ≈ ECS Fargate + ALB num serviço só (o ingress já vem junto).
# -----------------------------------------------------------------------------

terraform {
  required_version = ">= 1.10"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.14"
    }
  }

  # storage_account_name vem de -backend-config
  backend "azurerm" {
    resource_group_name = "cloud-lab-base-rg"
    container_name      = "tfstate"
    key                 = "cloud-lab/app.tfstate"
    use_azuread_auth    = true
  }
}

provider "azurerm" {
  features {}
  subscription_id = var.subscription_id
  # A CI só tem permissão no RG da app; não tenta registrar providers na assinatura
  resource_provider_registrations = "none"
}

data "azurerm_resource_group" "app" {
  name = "cloud-lab-app-rg"
}

data "azurerm_user_assigned_identity" "app" {
  name                = "cloud-lab-app-identity"
  resource_group_name = "cloud-lab-base-rg"
}

locals {
  tags = { project = "cloud-lab", managed_by = "terraform" }
}

# Logs do ambiente (≈ CloudWatch Logs). Cota diária baixa = sem surpresa na fatura.
resource "azurerm_log_analytics_workspace" "lab" {
  name                = "cloud-lab-logs"
  resource_group_name = data.azurerm_resource_group.app.name
  location            = data.azurerm_resource_group.app.location
  sku                 = "PerGB2018"
  retention_in_days   = 30
  daily_quota_gb      = 0.1
  tags                = local.tags
}

# Ambiente ≈ cluster ECS
resource "azurerm_container_app_environment" "lab" {
  name                       = "cloud-lab-env"
  resource_group_name        = data.azurerm_resource_group.app.name
  location                   = data.azurerm_resource_group.app.location
  log_analytics_workspace_id = azurerm_log_analytics_workspace.lab.id
  tags                       = local.tags
}

# Container App ≈ service + task definition + ALB
resource "azurerm_container_app" "app" {
  name                         = "cloud-lab"
  resource_group_name          = data.azurerm_resource_group.app.name
  container_app_environment_id = azurerm_container_app_environment.lab.id
  revision_mode                = "Single"
  tags                         = local.tags

  identity {
    type         = "UserAssigned"
    identity_ids = [data.azurerm_user_assigned_identity.app.id]
  }

  registry {
    server   = var.acr_login_server
    identity = data.azurerm_user_assigned_identity.app.id
  }

  template {
    min_replicas = 0 # escala até zero quando ninguém usa → custo ~0
    max_replicas = 2

    container {
      name   = "app"
      image  = var.image
      cpu    = 0.25
      memory = "0.5Gi"

      env {
        name  = "APP_VERSION"
        value = element(split(":", var.image), length(split(":", var.image)) - 1)
      }

      liveness_probe {
        transport = "HTTP"
        port      = 8000
        path      = "/health"
      }

      readiness_probe {
        transport = "HTTP"
        port      = 8000
        path      = "/health"
      }
    }

    http_scale_rule {
      name                = "http"
      concurrent_requests = "20"
    }
  }

  ingress {
    external_enabled = true
    target_port      = 8000
    transport        = "auto"

    traffic_weight {
      latest_revision = true
      percentage      = 100
    }

    # ≈ security group do ALB: só os IPs dela
    dynamic "ip_security_restriction" {
      for_each = var.allowed_cidrs
      content {
        name             = "allow-${replace(ip_security_restriction.value, "/[./]/", "-")}"
        action           = "Allow"
        ip_address_range = ip_security_restriction.value
      }
    }
  }
}
