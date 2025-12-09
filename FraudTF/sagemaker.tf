# SageMaker Model A (Autoencoder)
resource "aws_sagemaker_model" "model_a" {
  name               = "${local.name_prefix}-model-a"
  execution_role_arn = aws_iam_role.sagemaker_role.arn

  primary_container {
    image          = var.model_a_image_uri
    model_data_url = "s3://${aws_s3_bucket.model_bucket.bucket}/autoencoder/model.tar.gz"
    
    environment = {
      SAGEMAKER_PROGRAM = "inference.py"
      SAGEMAKER_SUBMIT_DIRECTORY = "/opt/ml/code"
    }
  }
}

resource "aws_sagemaker_endpoint_configuration" "model_a_config" {
  name = "${local.name_prefix}-model-a-config"

  production_variants {
    variant_name           = "AllTraffic"
    model_name             = aws_sagemaker_model.model_a.name
    initial_instance_count = 1
    instance_type          = "ml.m5.large"
  }
}

resource "aws_sagemaker_endpoint" "model_a_endpoint" {
  name                 = "${local.name_prefix}-model-a-endpoint"
  endpoint_config_name = aws_sagemaker_endpoint_configuration.model_a_config.name
}

# SageMaker Model B (XGBoost)
resource "aws_sagemaker_model" "model_b" {
  name               = "${local.name_prefix}-model-b"
  execution_role_arn = aws_iam_role.sagemaker_role.arn

  primary_container {
    image          = var.model_b_image_uri
    model_data_url = "s3://${aws_s3_bucket.model_bucket.bucket}/xgboost/model.tar.gz"
  }
}

resource "aws_sagemaker_endpoint_configuration" "model_b_config" {
  name = "${local.name_prefix}-model-b-config"

  production_variants {
    variant_name           = "AllTraffic"
    model_name             = aws_sagemaker_model.model_b.name
    initial_instance_count = 1
    instance_type          = "ml.m5.large"
  }
}

resource "aws_sagemaker_endpoint" "model_b_endpoint" {
  name                 = "${local.name_prefix}-model-b-endpoint"
  endpoint_config_name = aws_sagemaker_endpoint_configuration.model_b_config.name
}