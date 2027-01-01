# -----------------------------------------------------------------------------
# BOOTSTRAP AZURE — roda UMA vez, da máquina dela, logada com `az login`.
# Cria o que precisa sobreviver ao destroy noturno:
#   - Resource group "base" (state + registry + identidade)
#   - Storage account para o state remoto do Terraform
#   - Azure Container Registry (ACR) — Basic tem custo diário, sai dos créditos
#   - Identidade gerenciada que o Container App usa para puxar imagem do ACR
#   - App registration + federated credentials (OIDC) para o GitHub Actions
#   - Resource group "app", VAZIO, onde a CI tem permissão de Contributor
#
# Equivalências com a AWS (exercício da Fase 7):
#   Resource group ≈ (não existe igual — é um "agrupador" de recursos)
#   Storage account + container ≈ bucket S3
#   ACR ≈ ECR | App registration + federated credential ≈ OIDC provider + IAM role
# -----------------------------------------------------------------------------

terraform {
  required_version = ">= 1.10"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.14"
    }
    azuread = {
      source  = "hashicorp/azuread"
      version = "~> 3.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

provider "azurerm" {
  features {}
  subscription_id     = var.subscription_id
  storage_use_azuread = true # a storage account não aceita chave de acesso
  # Registra na assinatura os "tipos de recurso" que o lab usa
  resource_providers_to_register = [
    "Microsoft.App",
    "Microsoft.OperationalInsights",
    "Microsoft.ContainerRegistry",
    "Microsoft.ManagedIdentity",
  ]
}

provider "azuread" {}

data "azurerm_client_config" "current" {}

resource "random_string" "suffix" {
  length  = 6
  upper   = false
  special = false
}

locals {
  tags = { project = "cloud-lab", managed_by = "terraform-bootstrap" }
}

# ---------------- Resource groups ----------------
resource "azurerm_resource_group" "base" {
  name     = "cloud-lab-base-rg"
  location = var.location
  tags     = local.tags
}

resource "azurerm_resource_group" "app" {
  name     = "cloud-lab-app-rg"
  location = var.location
  tags     = local.tags
}

# ---------------- State remoto ----------------
resource "azurerm_storage_account" "tfstate" {
  name                            = "cloudlabtf${random_string.suffix.result}"
  resource_group_name             = azurerm_resource_group.base.name
  location                        = azurerm_resource_group.base.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = false # só acesso via Entra ID (sem chave de conta)
  tags                            = local.tags

  blob_properties {
    versioning_enabled = true
  }
}

resource "azurerm_storage_container" "tfstate" {
  name                  = "tfstate"
  storage_account_id    = azurerm_storage_account.tfstate.id
  container_access_type = "private"
}

# Quem roda o bootstrap também precisa ler/escrever o state da app
resource "azurerm_role_assignment" "me_state" {
  scope                = azurerm_storage_account.tfstate.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = data.azurerm_client_config.current.object_id
}

# ---------------- Registry ----------------
resource "azurerm_container_registry" "acr" {
  name                = "cloudlab${random_string.suffix.result}"
  resource_group_name = azurerm_resource_group.base.name
  location            = azurerm_resource_group.base.location
  sku                 = "Basic"
  admin_enabled       = false # nada de usuário/senha de admin
  tags                = local.tags
}

# ---------------- Identidade do Container App ----------------
resource "azurerm_user_assigned_identity" "app" {
  name                = "cloud-lab-app-identity"
  resource_group_name = azurerm_resource_group.base.name
  location            = azurerm_resource_group.base.location
  tags                = local.tags
}

resource "azurerm_role_assignment" "app_acr_pull" {
  scope                = azurerm_container_registry.acr.id
  role_definition_name = "AcrPull"
  principal_id         = azurerm_user_assigned_identity.app.principal_id
}

# ---------------- GitHub Actions via OIDC ----------------
resource "azuread_application" "github" {
  display_name = "cloud-lab-github-actions"
}

resource "azuread_service_principal" "github" {
  client_id = azuread_application.github.client_id
}

resource "azuread_application_federated_identity_credential" "main" {
  application_id = azuread_application.github.id
  display_name   = "github-main"
  audiences      = ["api://AzureADTokenExchange"]
  issuer         = "https://token.actions.githubusercontent.com"
  subject        = "repo:${var.github_repo}:ref:refs/heads/main"
}

resource "azuread_application_federated_identity_credential" "pr" {
  application_id = azuread_application.github.id
  display_name   = "github-pull-request"
  audiences      = ["api://AzureADTokenExchange"]
  issuer         = "https://token.actions.githubusercontent.com"
  subject        = "repo:${var.github_repo}:pull_request"
}

# Permissões da CI — cada uma no menor escopo possível:
resource "azurerm_role_assignment" "ci_app_rg" {
  scope                = azurerm_resource_group.app.id
  role_definition_name = "Contributor" # só no RG da app, não na assinatura
  principal_id         = azuread_service_principal.github.object_id
}

resource "azurerm_role_assignment" "ci_state" {
  scope                = azurerm_storage_container.tfstate.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azuread_service_principal.github.object_id
}

resource "azurerm_role_assignment" "ci_acr_push" {
  scope                = azurerm_container_registry.acr.id
  role_definition_name = "AcrPush"
  principal_id         = azuread_service_principal.github.object_id
}

# Para anexar a identidade ao Container App, a CI precisa poder "usar" a identidade
resource "azurerm_role_assignment" "ci_identity_operator" {
  scope                = azurerm_user_assigned_identity.app.id
  role_definition_name = "Managed Identity Operator"
  principal_id         = azuread_service_principal.github.object_id
}

# ---------------- Orçamento ----------------
resource "azurerm_consumption_budget_subscription" "lab" {
  name            = "cloud-lab-monthly"
  subscription_id = "/subscriptions/${var.subscription_id}"
  amount          = var.budget_usd
  time_grain      = "Monthly"

  time_period {
    start_date = formatdate("YYYY-MM-01'T'00:00:00Z", timestamp())
  }

  notification {
    enabled        = true
    threshold      = 20
    operator       = "GreaterThan"
    contact_emails = [var.alert_email]
  }

  lifecycle {
    ignore_changes = [time_period]
  }
}
