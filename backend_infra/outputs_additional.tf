# CloudFront Distribution URL
output "cloudfront_url" {
  description = "CloudFront distribution URL for static web content"
  value       = "https://${aws_cloudfront_distribution.static_web.domain_name}"
}

# S3 Static Web Bucket
output "static_web_bucket" {
  description = "S3 bucket for static web hosting"
  value       = aws_s3_bucket.static_web.bucket
}

# VPN Connection Details
output "vpn_connection_id" {
  description = "VPN connection ID for on-premise integration"
  value       = aws_vpn_connection.main.id
}

output "vpn_tunnel1_address" {
  description = "VPN tunnel 1 address"
  value       = aws_vpn_connection.main.tunnel1_address
}

output "vpn_tunnel2_address" {
  description = "VPN tunnel 2 address"
  value       = aws_vpn_connection.main.tunnel2_address
}

# VPC Endpoint for API Gateway
output "api_gateway_vpc_endpoint" {
  description = "VPC endpoint for API Gateway (PrivateLink)"
  value       = aws_vpc_endpoint.api_gateway.id
}



# WAF Web ACL
output "waf_web_acl_arn" {
  description = "WAF Web ACL ARN"
  value       = aws_wafv2_web_acl.main.arn
}

# QuickSight Data Source
output "quicksight_data_source_id" {
  description = "QuickSight data source ID"
  value       = aws_quicksight_data_source.s3_data_lake.data_source_id
}
