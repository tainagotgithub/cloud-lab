terraform {
  required_version = ">= 1.10"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.80"
    }
  }

  # Bucket vem de backend.hcl (ou -backend-config na CI):
  #   terraform init -backend-config="bucket=cloud-lab-tfstate-<ACCOUNT_ID>"
  # use_lockfile = lock nativo do S3, sem precisar de tabela DynamoDB.
  backend "s3" {
    key          = "cloud-lab/app.tfstate"
    region       = "us-east-1"
    use_lockfile = true
    encrypt      = true
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      Project   = "cloud-lab"
      ManagedBy = "terraform"
    }
  }
}
