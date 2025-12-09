# Kinesis Data Stream
resource "aws_kinesis_stream" "data_stream" {
  name             = "${local.name_prefix}-data-stream"
  shard_count      = var.kinesis_shard_count
  retention_period = 24

  shard_level_metrics = [
    "IncomingRecords",
    "OutgoingRecords",
  ]

  stream_mode_details {
    stream_mode = "PROVISIONED"
  }
}