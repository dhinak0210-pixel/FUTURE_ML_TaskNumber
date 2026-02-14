variable "aws_region" {
  description = "The AWS region to deploy to"
  type        = "string"
  default     = "us-east-1"
}

variable "db_password" {
  description = "Password for the RDS instance"
  type        = "string"
  sensitive   = true
}
