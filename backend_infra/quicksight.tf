# QuickSight Data Source (S3)
resource "aws_quicksight_data_source" "s3_data_lake" {
  data_source_id = "${local.name_prefix}-s3-datasource"
  name           = "${local.name_prefix}-data-lake"
  type           = "S3"

  parameters {
    s3 {
      manifest_file_location {
        bucket = aws_s3_bucket.result_bucket.bucket
        key    = "manifest.json"
      }
    }
  }

  permission {
    principal = "arn:aws:quicksight:${var.aws_region}:${data.aws_caller_identity.current.account_id}:user/default/${var.quicksight_user}"
    actions = [
      "quicksight:DescribeDataSource",
      "quicksight:DescribeDataSourcePermissions",
      "quicksight:PassDataSource",
      "quicksight:UpdateDataSource",
      "quicksight:DeleteDataSource",
      "quicksight:UpdateDataSourcePermissions"
    ]
  }
}

# Data source for current AWS account
data "aws_caller_identity" "current" {}
