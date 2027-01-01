# Estes valores NÃO são segredos (são identificadores), mas vão como
# secrets/variables do GitHub para não ficarem espalhados no código.
output "AZURE_CLIENT_ID" {
  value = azuread_application.github.client_id
}

output "AZURE_TENANT_ID" {
  value = data.azurerm_client_config.current.tenant_id
}

output "AZURE_SUBSCRIPTION_ID" {
  value = var.subscription_id
}

output "TF_STATE_STORAGE_ACCOUNT" {
  value = azurerm_storage_account.tfstate.name
}

output "ACR_NAME" {
  value = azurerm_container_registry.acr.name
}

output "ACR_LOGIN_SERVER" {
  value = azurerm_container_registry.acr.login_server
}
