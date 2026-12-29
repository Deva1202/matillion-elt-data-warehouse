terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

variable "aws_region" {
  default = "us-east-1"
}

variable "project_name" {
  default = "matillion-elt-demo"
}

resource "aws_s3_bucket" "matillion_stage" {
  bucket_prefix = "${var.project_name}-stage-"
  force_destroy = true
}

resource "aws_s3_object" "raw_orders" {
  bucket = aws_s3_bucket.matillion_stage.id
  key    = "raw/raw_orders.csv"
  source = "${path.module}/../data/raw_orders.csv"
  etag   = filemd5("${path.module}/../data/raw_orders.csv")
}

resource "aws_s3_object" "raw_customers" {
  bucket = aws_s3_bucket.matillion_stage.id
  key    = "raw/raw_customers.csv"
  source = "${path.module}/../data/raw_customers.csv"
  etag   = filemd5("${path.module}/../data/raw_customers.csv")
}

resource "aws_sns_topic" "elt_alerts" {
  name = "${var.project_name}-alerts"
}

resource "aws_iam_role" "matillion_role" {
  name = "${var.project_name}-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "matillion_s3_sns" {
  name = "${var.project_name}-s3-sns-policy"
  role = aws_iam_role.matillion_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action   = ["s3:GetObject", "s3:PutObject", "s3:ListBucket"]
        Effect   = "Allow"
        Resource = [aws_s3_bucket.matillion_stage.arn, "${aws_s3_bucket.matillion_stage.arn}/*"]
      },
      {
        Action   = ["sns:Publish"]
        Effect   = "Allow"
        Resource = aws_sns_topic.elt_alerts.arn
      }
    ]
  })
}

output "s3_staging_bucket" {
  value = aws_s3_bucket.matillion_stage.bucket
}

output "sns_alert_topic_arn" {
  value = aws_sns_topic.elt_alerts.arn
}
