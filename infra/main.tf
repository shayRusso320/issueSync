terraform {
  required_version = ">= 1.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  backend "s3" {
    bucket         = "shayr-tfstate-bucket"
    key            = "issueSync/terraform.tfstate"
    region         = "eu-north-1"
    use_lockfile   = true
  }
}

provider "aws" {
  region = "eu-north-1"
}
