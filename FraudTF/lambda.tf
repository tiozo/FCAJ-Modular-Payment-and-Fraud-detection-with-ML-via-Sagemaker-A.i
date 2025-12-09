# Lambda function for API Handler
resource "aws_lambda_function" "api_handler" {
  filename         = "api_handler.zip"
  function_name    = "${local.name_prefix}-api-handler"
  role            = aws_iam_role.api_handler_role.arn
  handler         = "lambda_function.lambda_handler"
  runtime         = "python3.11"
  timeout         = var.lambda_timeout
  source_code_hash = data.archive_file.api_handler_zip.output_base64sha256

  environment {
    variables = {
      MODEL_A_ENDPOINT = aws_sagemaker_endpoint.model_a_endpoint.name
      MODEL_B_ENDPOINT = aws_sagemaker_endpoint.model_b_endpoint.name
      RESULT_BUCKET    = aws_s3_bucket.result_bucket.bucket
    }
  }

  depends_on = [data.archive_file.api_handler_zip]
}

# Lambda function for Stream Handler
resource "aws_lambda_function" "stream_handler" {
  filename         = "stream_handler.zip"
  function_name    = "${local.name_prefix}-stream-handler"
  role            = aws_iam_role.stream_handler_role.arn
  handler         = "lambda_function.lambda_handler"
  runtime         = "python3.11"
  timeout         = var.lambda_timeout
  source_code_hash = data.archive_file.stream_handler_zip.output_base64sha256

  environment {
    variables = {
      RESULT_BUCKET = aws_s3_bucket.result_bucket.bucket
    }
  }

  depends_on = [data.archive_file.stream_handler_zip]
}

# Event source mapping for Kinesis
resource "aws_lambda_event_source_mapping" "kinesis_trigger" {
  event_source_arn  = aws_kinesis_stream.data_stream.arn
  function_name     = aws_lambda_function.stream_handler.arn
  starting_position = "LATEST"
  batch_size        = 10
}

# Create Lambda deployment packages
data "archive_file" "api_handler_zip" {
  type        = "zip"
  output_path = "api_handler.zip"
  source {
    content  = file("${path.module}/lambda_code/lambda_function.py")
    filename = "lambda_function.py"
  }
}

data "archive_file" "stream_handler_zip" {
  type        = "zip"
  output_path = "stream_handler.zip"
  source {
    content  = file("${path.module}/lambda_code/stream_handler.py")
    filename = "lambda_function.py"
  }
}