output "state_bucket" {
  description = "Use no backend de infra/aws/app (backend.hcl) e no secret TF_STATE_BUCKET"
  value       = aws_s3_bucket.tfstate.bucket
}

output "ecr_repository_url" {
  description = "Cadastre como variable ECR_REPOSITORY_URL no GitHub"
  value       = aws_ecr_repository.app.repository_url
}

output "github_role_arn" {
  description = "Cadastre como secret AWS_ROLE_ARN no GitHub"
  value       = aws_iam_role.github_actions.arn
}
