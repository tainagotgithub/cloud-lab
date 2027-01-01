output "url" {
  description = "Endereço da API"
  value       = "http://${aws_lb.app.dns_name}"
}

output "log_group" {
  value = aws_cloudwatch_log_group.app.name
}
