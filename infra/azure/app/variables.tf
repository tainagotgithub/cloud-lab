variable "subscription_id" {
  type = string
}

variable "image" {
  description = "ex.: cloudlababc123.azurecr.io/cloud-lab:abc123"
  type        = string
}

variable "acr_login_server" {
  type = string
}

variable "allowed_cidrs" {
  description = "IPs que podem acessar a app, ex.: [\"203.0.113.10/32\"]"
  type        = list(string)

  validation {
    condition     = !contains(var.allowed_cidrs, "0.0.0.0/0")
    error_message = "Não abra a app para a internet inteira. Use o seu IP /32."
  }
}
