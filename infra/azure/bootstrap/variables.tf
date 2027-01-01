variable "subscription_id" {
  description = "ID da assinatura (az account show --query id -o tsv)"
  type        = string
}

variable "location" {
  type    = string
  default = "eastus"
}

variable "github_repo" {
  description = "owner/nome do repositório"
  type        = string
}

variable "alert_email" {
  type = string
}

variable "budget_usd" {
  type    = number
  default = 10
}
