variable "region" {
  description = "Região única do lab"
  type        = string
  default     = "us-east-1"
}

variable "github_repo" {
  description = "Repositório no formato owner/nome, ex.: maria/cloud-lab"
  type        = string
}

variable "alert_email" {
  description = "E-mail que recebe os alertas de orçamento"
  type        = string
}

variable "budget_usd" {
  description = "Limite mensal em USD para o alerta de orçamento"
  type        = string
  default     = "5"
}
