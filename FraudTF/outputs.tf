output "api_gateway_url" {
  description = "URL of the API Gateway"
  value       = aws_apigatewayv2_api.main.api_endpoint
}

output "predict_endpoint_url" {
  description = "Full URL for the predict endpoint"
  value       = "${aws_apigatewayv2_api.main.api_endpoint}/predict"
}

output "model_bucket_name" {
  description = "Name of the S3 bucket for models"
  value       = aws_s3_bucket.model_bucket.bucket
}

output "result_bucket_name" {
  description = "Name of the S3 bucket for results"
  value       = aws_s3_bucket.result_bucket.bucket
}

output "kinesis_stream_name" {
  description = "Name of the Kinesis Data Stream"
  value       = aws_kinesis_stream.data_stream.name
}

output "model_a_endpoint_name" {
  description = "Name of SageMaker Model A endpoint"
  value       = aws_sagemaker_endpoint.model_a_endpoint.name
}

output "model_b_endpoint_name" {
  description = "Name of SageMaker Model B endpoint"
  value       = aws_sagemaker_endpoint.model_b_endpoint.name
}

output "api_handler_function_name" {
  description = "Name of the API Handler Lambda function"
  value       = aws_lambda_function.api_handler.function_name
}

output "stream_handler_function_name" {
  description = "Name of the Stream Handler Lambda function"
  value       = aws_lambda_function.stream_handler.function_name
}