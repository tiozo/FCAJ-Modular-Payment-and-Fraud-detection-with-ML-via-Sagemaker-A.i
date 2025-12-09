variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Project name prefix"
  type        = string
  default     = "aiml-serverless"
}

# Model URLs are constructed dynamically using the bucket name

variable "model_a_image_uri" {
  description = "ECR image URI for Model A"
  type        = string
  default     = "763104351884.dkr.ecr.us-east-1.amazonaws.com/pytorch-inference:2.0.0-cpu-py310-ubuntu20.04-sagemaker"
}

variable "model_b_image_uri" {
  description = "ECR image URI for Model B"
  type        = string
  default     = "683313688378.dkr.ecr.us-east-1.amazonaws.com/sagemaker-xgboost:1.5-1"
}

variable "lambda_timeout" {
  description = "Lambda function timeout in seconds"
  type        = number
  default     = 30
}

variable "kinesis_shard_count" {
  description = "Number of Kinesis shards"
  type        = number
  default     = 1
}

variable "quicksight_user" {
  description = "QuickSight user name for permissions"
  type        = string
  default     = "admin"
}

variable "onprem_public_ip" {
  description = "On-premise public IP for VPN connection"
  type        = string
  default     = "1.2.3.4"
}

variable "onprem_cidr" {
  description = "On-premise CIDR block"
  type        = string
  default     = "192.168.0.0/16"
}