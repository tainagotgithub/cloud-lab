variable "region" {
  type    = string
  default = "us-east-1"
}

variable "image" {
  description = "Imagem completa, ex.: 123456789012.dkr.ecr.us-east-1.amazonaws.com/cloud-lab:abc123"
  type        = string
}

variable "allowed_cidrs" {
  description = "IPs que podem acessar o ALB, ex.: [\"203.0.113.10/32\"] (descubra o seu com: curl ifconfig.me)"
  type        = list(string)

  validation {
    condition     = !contains(var.allowed_cidrs, "0.0.0.0/0")
    error_message = "Não abra o ALB para a internet inteira. Use o seu IP /32."
  }
}

variable "desired_count" {
  description = "Quantas tasks rodando"
  type        = number
  default     = 2
}

variable "container_insights" {
  description = "Liga o Container Insights (gera métricas extras no CloudWatch — tem custo)"
  type        = bool
  default     = false
}
