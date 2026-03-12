terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.4"
    }
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = var.project_name
      Environment = var.environment
      ManagedBy   = "Terraform"
      Owner       = var.owner
      Repository  = "github.com/KislayaSrivastava/event-driven-order-system"
    }
  }
}

###########################################
# DynamoDB Tables
###########################################

# Orders Table
resource "aws_dynamodb_table" "orders" {
  name             = "${var.project_name}-orders-${var.environment}"
  billing_mode     = "PAY_PER_REQUEST"
  hash_key         = "PK"
  range_key        = "SK"
  stream_enabled   = true
  stream_view_type = "NEW_AND_OLD_IMAGES"

  attribute {
    name = "PK"
    type = "S"
  }

  attribute {
    name = "SK"
    type = "S"
  }

  attribute {
    name = "GSI1PK"
    type = "S"
  }

  attribute {
    name = "GSI1SK"
    type = "S"
  }

  global_secondary_index {
    name            = "GSI1"
    hash_key        = "GSI1PK"
    range_key       = "GSI1SK"
    projection_type = "ALL"
  }

  point_in_time_recovery {
    enabled = var.enable_point_in_time_recovery
  }

  server_side_encryption {
    enabled = true
  }

  tags = {
    Name = "${var.project_name}-orders-table"
  }
}

# Inventory Table
resource "aws_dynamodb_table" "inventory" {
  name         = "${var.project_name}-inventory-${var.environment}"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "PK"
  range_key    = "SK"

  attribute {
    name = "PK"
    type = "S"
  }

  attribute {
    name = "SK"
    type = "S"
  }

  point_in_time_recovery {
    enabled = var.enable_point_in_time_recovery
  }

  server_side_encryption {
    enabled = true
  }

  tags = {
    Name = "${var.project_name}-inventory-table"
  }
}

###########################################
# EventBridge
###########################################

# Custom Event Bus
resource "aws_cloudwatch_event_bus" "order_events" {
  name = "${var.project_name}-events-${var.environment}"

  tags = {
    Name = "${var.project_name}-event-bus"
  }
}

###########################################
# IAM Roles and Policies
###########################################

# Lambda Execution Role
resource "aws_iam_role" "lambda_execution" {
  name = "${var.project_name}-lambda-execution-${var.environment}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Name = "${var.project_name}-lambda-role"
  }
}

# Lambda DynamoDB Policy
resource "aws_iam_role_policy" "lambda_dynamodb" {
  name = "${var.project_name}-lambda-dynamodb-policy"
  role = aws_iam_role.lambda_execution.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "dynamodb:PutItem",
          "dynamodb:GetItem",
          "dynamodb:UpdateItem",
          "dynamodb:DeleteItem",
          "dynamodb:Query",
          "dynamodb:Scan",
          "dynamodb:BatchGetItem",
          "dynamodb:BatchWriteItem"
        ]
        Resource = [
          aws_dynamodb_table.orders.arn,
          "${aws_dynamodb_table.orders.arn}/index/*",
          aws_dynamodb_table.inventory.arn,
          "${aws_dynamodb_table.inventory.arn}/index/*"
        ]
      }
    ]
  })
}

# Lambda EventBridge Policy
resource "aws_iam_role_policy" "lambda_eventbridge" {
  name = "${var.project_name}-lambda-eventbridge-policy"
  role = aws_iam_role.lambda_execution.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "events:PutEvents"
        ]
        Resource = aws_cloudwatch_event_bus.order_events.arn
      }
    ]
  })
}

# Lambda CloudWatch Logs Policy
resource "aws_iam_role_policy_attachment" "lambda_logs" {
  role       = aws_iam_role.lambda_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# Lambda X-Ray Policy
resource "aws_iam_role_policy_attachment" "lambda_xray" {
  role       = aws_iam_role.lambda_execution.name
  policy_arn = "arn:aws:iam::aws:policy/AWSXRayDaemonWriteAccess"
}

###########################################
# Lambda Functions
###########################################

# Create Lambda deployment packages
data "archive_file" "create_order" {
  type        = "zip"
  source_dir  = "${path.module}/../../src/services/order-service/functions/create_order"
  output_path = "${path.module}/../../build/create_order.zip"
}

data "archive_file" "get_orders" {
  type        = "zip"
  source_dir  = "${path.module}/../../src/services/order-service/functions/get_orders"
  output_path = "${path.module}/../../build/get_orders.zip"
}

# Lambda Function - Create Order
resource "aws_lambda_function" "create_order" {
  filename         = data.archive_file.create_order.output_path
  function_name    = "${var.project_name}-create-order-${var.environment}"
  role             = aws_iam_role.lambda_execution.arn
  handler          = "lambda_function.lambda_handler"
  source_code_hash = data.archive_file.create_order.output_base64sha256
  runtime          = var.lambda_runtime
  timeout          = var.lambda_timeout
  memory_size      = var.lambda_memory_size

  environment {
    variables = {
      ORDERS_TABLE_NAME = aws_dynamodb_table.orders.name
      EVENT_BUS_NAME    = aws_cloudwatch_event_bus.order_events.name
      ENVIRONMENT       = var.environment
    }
  }

  tracing_config {
    mode = var.enable_xray_tracing ? "Active" : "PassThrough"
  }

  tags = {
    Name = "${var.project_name}-create-order"
  }
}

# Lambda Function - Get Orders
resource "aws_lambda_function" "get_orders" {
  filename         = data.archive_file.get_orders.output_path
  function_name    = "${var.project_name}-get-orders-${var.environment}"
  role             = aws_iam_role.lambda_execution.arn
  handler          = "lambda_function.lambda_handler"
  source_code_hash = data.archive_file.get_orders.output_base64sha256
  runtime          = var.lambda_runtime
  timeout          = var.lambda_timeout
  memory_size      = var.lambda_memory_size

  environment {
    variables = {
      ORDERS_TABLE_NAME = aws_dynamodb_table.orders.name
      ENVIRONMENT       = var.environment
    }
  }

  tracing_config {
    mode = var.enable_xray_tracing ? "Active" : "PassThrough"
  }

  tags = {
    Name = "${var.project_name}-get-orders"
  }
}

# CloudWatch Log Groups
resource "aws_cloudwatch_log_group" "create_order" {
  name              = "/aws/lambda/${aws_lambda_function.create_order.function_name}"
  retention_in_days = var.log_retention_days

  tags = {
    Name = "${var.project_name}-create-order-logs"
  }
}

resource "aws_cloudwatch_log_group" "get_orders" {
  name              = "/aws/lambda/${aws_lambda_function.get_orders.function_name}"
  retention_in_days = var.log_retention_days

  tags = {
    Name = "${var.project_name}-get-orders-logs"
  }
}

###########################################
# API Gateway
###########################################

# REST API
resource "aws_api_gateway_rest_api" "order_api" {
  name        = "${var.project_name}-api-${var.environment}"
  description = "Event-Driven Order Processing API"

  endpoint_configuration {
    types = ["REGIONAL"]
  }

  tags = {
    Name = "${var.project_name}-api"
  }
}

# API Gateway Resource - /orders
resource "aws_api_gateway_resource" "orders" {
  rest_api_id = aws_api_gateway_rest_api.order_api.id
  parent_id   = aws_api_gateway_rest_api.order_api.root_resource_id
  path_part   = "orders"
}

# API Gateway Resource - /orders/{orderId}
resource "aws_api_gateway_resource" "order_by_id" {
  rest_api_id = aws_api_gateway_rest_api.order_api.id
  parent_id   = aws_api_gateway_resource.orders.id
  path_part   = "{orderId}"
}

# POST /orders
resource "aws_api_gateway_method" "create_order" {
  rest_api_id      = aws_api_gateway_rest_api.order_api.id
  resource_id      = aws_api_gateway_resource.orders.id
  http_method      = "POST"
  authorization    = "NONE"
  api_key_required = true
}

resource "aws_api_gateway_integration" "create_order" {
  rest_api_id             = aws_api_gateway_rest_api.order_api.id
  resource_id             = aws_api_gateway_resource.orders.id
  http_method             = aws_api_gateway_method.create_order.http_method
  integration_http_method = "POST"
  type                    = "AWS_PROXY"
  uri                     = aws_lambda_function.create_order.invoke_arn
}

# GET /orders
resource "aws_api_gateway_method" "get_orders" {
  rest_api_id      = aws_api_gateway_rest_api.order_api.id
  resource_id      = aws_api_gateway_resource.orders.id
  http_method      = "GET"
  authorization    = "NONE"
  api_key_required = true
}

resource "aws_api_gateway_integration" "get_orders" {
  rest_api_id             = aws_api_gateway_rest_api.order_api.id
  resource_id             = aws_api_gateway_resource.orders.id
  http_method             = aws_api_gateway_method.get_orders.http_method
  integration_http_method = "POST"
  type                    = "AWS_PROXY"
  uri                     = aws_lambda_function.get_orders.invoke_arn
}

# GET /orders/{orderId}
resource "aws_api_gateway_method" "get_order_by_id" {
  rest_api_id      = aws_api_gateway_rest_api.order_api.id
  resource_id      = aws_api_gateway_resource.order_by_id.id
  http_method      = "GET"
  authorization    = "NONE"
  api_key_required = true
}

resource "aws_api_gateway_integration" "get_order_by_id" {
  rest_api_id             = aws_api_gateway_rest_api.order_api.id
  resource_id             = aws_api_gateway_resource.order_by_id.id
  http_method             = aws_api_gateway_method.get_order_by_id.http_method
  integration_http_method = "POST"
  type                    = "AWS_PROXY"
  uri                     = aws_lambda_function.get_orders.invoke_arn
}

# Lambda Permissions
resource "aws_lambda_permission" "api_gateway_create_order" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.create_order.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_api_gateway_rest_api.order_api.execution_arn}/*/*"
}

resource "aws_lambda_permission" "api_gateway_get_orders" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.get_orders.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_api_gateway_rest_api.order_api.execution_arn}/*/*"
}

# API Gateway Deployment
resource "aws_api_gateway_deployment" "order_api" {
  rest_api_id = aws_api_gateway_rest_api.order_api.id

  triggers = {
    redeployment = sha1(jsonencode([
      aws_api_gateway_resource.orders.id,
      aws_api_gateway_resource.order_by_id.id,
      aws_api_gateway_method.create_order.id,
      aws_api_gateway_method.get_orders.id,
      aws_api_gateway_method.get_order_by_id.id,
      aws_api_gateway_integration.create_order.id,
      aws_api_gateway_integration.get_orders.id,
      aws_api_gateway_integration.get_order_by_id.id,
    ]))
  }

  lifecycle {
    create_before_destroy = true
  }

  depends_on = [
    aws_api_gateway_integration.create_order,
    aws_api_gateway_integration.get_orders,
    aws_api_gateway_integration.get_order_by_id
  ]
}

# API Gateway Stage
resource "aws_api_gateway_stage" "order_api" {
  deployment_id = aws_api_gateway_deployment.order_api.id
  rest_api_id   = aws_api_gateway_rest_api.order_api.id
  stage_name    = var.environment

  xray_tracing_enabled = var.enable_xray_tracing

  tags = {
    Name = "${var.project_name}-${var.environment}-stage"
  }
}

# API Gateway Usage Plan
resource "aws_api_gateway_usage_plan" "order_api" {
  name = "${var.project_name}-usage-plan-${var.environment}"

  api_stages {
    api_id = aws_api_gateway_rest_api.order_api.id
    stage  = aws_api_gateway_stage.order_api.stage_name
  }

  throttle_settings {
    burst_limit = var.api_throttle_burst_limit
    rate_limit  = var.api_throttle_rate_limit
  }

  quota_settings {
    limit  = var.api_quota_limit
    period = "DAY"
  }
}

# API Key
resource "aws_api_gateway_api_key" "order_api" {
  name    = "${var.project_name}-api-key-${var.environment}"
  enabled = true
}

# API Key Association
resource "aws_api_gateway_usage_plan_key" "order_api" {
  key_id        = aws_api_gateway_api_key.order_api.id
  key_type      = "API_KEY"
  usage_plan_id = aws_api_gateway_usage_plan.order_api.id
}

###########################################
# CloudWatch Dashboard
###########################################

resource "aws_cloudwatch_dashboard" "order_system" {
  dashboard_name = "${var.project_name}-dashboard-${var.environment}"

  dashboard_body = jsonencode({
    widgets = [
      {
        type = "metric"
        properties = {
          metrics = [
            ["AWS/Lambda", "Invocations", { stat = "Sum", label = "Lambda Invocations" }],
            [".", "Errors", { stat = "Sum", label = "Lambda Errors" }],
            [".", "Duration", { stat = "Average", label = "Avg Duration (ms)" }],
            [".", "ConcurrentExecutions", { stat = "Maximum", label = "Concurrent Executions" }]
          ]
          period = 300
          stat   = "Average"
          region = var.aws_region
          title  = "Lambda Metrics"
          yAxis = {
            left = {
              min = 0
            }
          }
        }
      },
      {
        type = "metric"
        properties = {
          metrics = [
            ["AWS/ApiGateway", "Count", { stat = "Sum", label = "API Requests" }],
            [".", "4XXError", { stat = "Sum", label = "4XX Errors" }],
            [".", "5XXError", { stat = "Sum", label = "5XX Errors" }],
            [".", "Latency", { stat = "Average", label = "Avg Latency (ms)" }]
          ]
          period = 300
          stat   = "Average"
          region = var.aws_region
          title  = "API Gateway Metrics"
        }
      },
      {
        type = "metric"
        properties = {
          metrics = [
            ["AWS/DynamoDB", "ConsumedReadCapacityUnits", { stat = "Sum" }],
            [".", "ConsumedWriteCapacityUnits", { stat = "Sum" }],
            [".", "UserErrors", { stat = "Sum" }],
            [".", "SystemErrors", { stat = "Sum" }]
          ]
          period = 300
          stat   = "Sum"
          region = var.aws_region
          title  = "DynamoDB Metrics"
        }
      }
    ]
  })
}

###########################################
# CloudWatch Alarms
###########################################

# Lambda Error Alarm
resource "aws_cloudwatch_metric_alarm" "lambda_errors" {
  alarm_name          = "${var.project_name}-lambda-errors-${var.environment}"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "Errors"
  namespace           = "AWS/Lambda"
  period              = "300"
  statistic           = "Sum"
  threshold           = "5"
  alarm_description   = "This metric monitors Lambda function errors"
  treat_missing_data  = "notBreaching"

  dimensions = {
    FunctionName = aws_lambda_function.create_order.function_name
  }
}

# API Gateway 5XX Errors Alarm
resource "aws_cloudwatch_metric_alarm" "api_5xx_errors" {
  alarm_name          = "${var.project_name}-api-5xx-errors-${var.environment}"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "5XXError"
  namespace           = "AWS/ApiGateway"
  period              = "300"
  statistic           = "Sum"
  threshold           = "10"
  alarm_description   = "This metric monitors API Gateway 5XX errors"
  treat_missing_data  = "notBreaching"

  dimensions = {
    ApiName = aws_api_gateway_rest_api.order_api.name
  }
}

###########################################
# SQS Queue for Inventory Processing
###########################################

# Dead Letter Queue for failed inventory processing
resource "aws_sqs_queue" "inventory_dlq" {
  name                      = "${var.project_name}-inventory-dlq-${var.environment}"
  message_retention_seconds = 1209600 # 14 days
  
  tags = {
    Name = "${var.project_name}-inventory-dlq"
  }
}

# Main inventory processing queue
resource "aws_sqs_queue" "inventory_queue" {
  name                       = "${var.project_name}-inventory-queue-${var.environment}"
  visibility_timeout_seconds = 180 # 3 minutes (3x Lambda timeout)
  message_retention_seconds  = 345600 # 4 days
  max_message_size           = 262144 # 256 KB
  delay_seconds             = 0
  receive_wait_time_seconds = 0

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.inventory_dlq.arn
    maxReceiveCount     = 3
  })

  tags = {
    Name = "${var.project_name}-inventory-queue"
  }
}

# SQS Queue Policy for EventBridge
resource "aws_sqs_queue_policy" "inventory_queue_policy" {
  queue_url = aws_sqs_queue.inventory_queue.url

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Service = "events.amazonaws.com"
        }
        Action   = "sqs:SendMessage"
        Resource = aws_sqs_queue.inventory_queue.arn
        Condition = {
          ArnEquals = {
            "aws:SourceArn" = aws_cloudwatch_event_rule.order_to_inventory.arn
          }
        }
      }
    ]
  })
}

###########################################
# SNS Topic for Notifications
###########################################

# SNS Topic for order notifications
resource "aws_sns_topic" "order_notifications" {
  name = "${var.project_name}-notifications-${var.environment}"

  tags = {
    Name = "${var.project_name}-notifications-topic"
  }
}

# SNS Topic Policy for EventBridge
resource "aws_sns_topic_policy" "order_notifications_policy" {
  arn = aws_sns_topic.order_notifications.arn

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Service = "events.amazonaws.com"
        }
        Action   = "SNS:Publish"
        Resource = aws_sns_topic.order_notifications.arn
        Condition = {
          ArnEquals = {
            "aws:SourceArn" = aws_cloudwatch_event_rule.order_to_notification.arn
          }
        }
      }
    ]
  })
}

###########################################
# EventBridge Rules
###########################################

# Rule to route OrderCreated events to SQS (Inventory)
resource "aws_cloudwatch_event_rule" "order_to_inventory" {
  name           = "${var.project_name}-order-to-inventory-${var.environment}"
  description    = "Route OrderCreated events to inventory processing queue"
  event_bus_name = aws_cloudwatch_event_bus.order_events.name

  event_pattern = jsonencode({
    source      = ["order.service"]
    detail-type = ["OrderCreated"]
  })

  tags = {
    Name = "${var.project_name}-order-to-inventory-rule"
  }
}

# Target: SQS Queue for inventory
resource "aws_cloudwatch_event_target" "order_to_inventory_target" {
  rule           = aws_cloudwatch_event_rule.order_to_inventory.name
  event_bus_name = aws_cloudwatch_event_bus.order_events.name
  arn            = aws_sqs_queue.inventory_queue.arn
}

# Rule to route OrderCreated events to SNS (Notifications)
resource "aws_cloudwatch_event_rule" "order_to_notification" {
  name           = "${var.project_name}-order-to-notification-${var.environment}"
  description    = "Route OrderCreated events to notification service"
  event_bus_name = aws_cloudwatch_event_bus.order_events.name

  event_pattern = jsonencode({
    source      = ["order.service"]
    detail-type = ["OrderCreated"]
  })

  tags = {
    Name = "${var.project_name}-order-to-notification-rule"
  }
}

# Target: SNS Topic for notifications
resource "aws_cloudwatch_event_target" "order_to_notification_target" {
  rule           = aws_cloudwatch_event_rule.order_to_notification.name
  event_bus_name = aws_cloudwatch_event_bus.order_events.name
  arn            = aws_sns_topic.order_notifications.arn
}

###########################################
# IAM Policies for New Services
###########################################

# SQS Policy for Inventory Lambda
resource "aws_iam_role_policy" "lambda_sqs" {
  name = "${var.project_name}-lambda-sqs-policy"
  role = aws_iam_role.lambda_execution.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "sqs:ReceiveMessage",
          "sqs:DeleteMessage",
          "sqs:GetQueueAttributes",
          "sqs:ChangeMessageVisibility"
        ]
        Resource = [
          aws_sqs_queue.inventory_queue.arn,
          aws_sqs_queue.inventory_dlq.arn
        ]
      }
    ]
  })
}

# SES Policy for Notification Lambda
resource "aws_iam_role_policy" "lambda_ses" {
  name = "${var.project_name}-lambda-ses-policy"
  role = aws_iam_role.lambda_execution.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "ses:SendEmail",
          "ses:SendRawEmail"
        ]
        Resource = "*"
      }
    ]
  })
}

###########################################
# Lambda Functions - Inventory Service
###########################################

# Create Lambda deployment package for inventory service
data "archive_file" "inventory_service" {
  type        = "zip"
  source_dir  = "${path.module}/../../src/services/inventory-service/functions/check_inventory"
  output_path = "${path.module}/../../build/inventory_service.zip"
}

# Lambda Function - Inventory Service
resource "aws_lambda_function" "inventory_service" {
  filename         = data.archive_file.inventory_service.output_path
  function_name    = "${var.project_name}-inventory-service-${var.environment}"
  role            = aws_iam_role.lambda_execution.arn
  handler         = "lambda_function.lambda_handler"
  source_code_hash = data.archive_file.inventory_service.output_base64sha256
  runtime         = var.lambda_runtime
  timeout         = 60
  memory_size     = var.lambda_memory_size

  environment {
    variables = {
      INVENTORY_TABLE_NAME = aws_dynamodb_table.inventory.name
      ORDERS_TABLE_NAME    = aws_dynamodb_table.orders.name
      DLQ_URL              = aws_sqs_queue.inventory_dlq.url
      ENVIRONMENT          = var.environment
    }
  }

  tracing_config {
    mode = var.enable_xray_tracing ? "Active" : "PassThrough"
  }

  tags = {
    Name = "${var.project_name}-inventory-service"
  }
}

# CloudWatch Log Group for Inventory Lambda
resource "aws_cloudwatch_log_group" "inventory_service" {
  name              = "/aws/lambda/${aws_lambda_function.inventory_service.function_name}"
  retention_in_days = var.log_retention_days

  tags = {
    Name = "${var.project_name}-inventory-service-logs"
  }
}

# Lambda Event Source Mapping - SQS to Inventory Lambda
resource "aws_lambda_event_source_mapping" "inventory_sqs_trigger" {
  event_source_arn = aws_sqs_queue.inventory_queue.arn
  function_name    = aws_lambda_function.inventory_service.function_name
  batch_size       = 10
  enabled          = true

  scaling_config {
    maximum_concurrency = 10
  }

  function_response_types = ["ReportBatchItemFailures"]
}

###########################################
# Lambda Functions - Notification Service
###########################################

# Create Lambda deployment package for notification service
data "archive_file" "notification_service" {
  type        = "zip"
  source_dir  = "${path.module}/../../src/services/notification-service/functions/send_notification"
  output_path = "${path.module}/../../build/notification_service.zip"
}

# Lambda Function - Notification Service
resource "aws_lambda_function" "notification_service" {
  filename         = data.archive_file.notification_service.output_path
  function_name    = "${var.project_name}-notification-service-${var.environment}"
  role            = aws_iam_role.lambda_execution.arn
  handler         = "lambda_function.lambda_handler"
  source_code_hash = data.archive_file.notification_service.output_base64sha256
  runtime         = var.lambda_runtime
  timeout         = 30
  memory_size     = var.lambda_memory_size

  environment {
    variables = {
      SENDER_EMAIL      = var.ses_sender_email
      ORDERS_TABLE_NAME = aws_dynamodb_table.orders.name
      ENVIRONMENT       = var.environment
    }
  }

  tracing_config {
    mode = var.enable_xray_tracing ? "Active" : "PassThrough"
  }

  tags = {
    Name = "${var.project_name}-notification-service"
  }
}

# CloudWatch Log Group for Notification Lambda
resource "aws_cloudwatch_log_group" "notification_service" {
  name              = "/aws/lambda/${aws_lambda_function.notification_service.function_name}"
  retention_in_days = var.log_retention_days

  tags = {
    Name = "${var.project_name}-notification-service-logs"
  }
}

# SNS Subscription - SNS to Notification Lambda
resource "aws_sns_topic_subscription" "notification_lambda_subscription" {
  topic_arn = aws_sns_topic.order_notifications.arn
  protocol  = "lambda"
  endpoint  = aws_lambda_function.notification_service.arn
}

# Lambda Permission for SNS to invoke Notification Lambda
resource "aws_lambda_permission" "sns_invoke_notification" {
  statement_id  = "AllowSNSInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.notification_service.function_name
  principal     = "sns.amazonaws.com"
  source_arn    = aws_sns_topic.order_notifications.arn
}

###########################################
# Updated CloudWatch Dashboard
###########################################

resource "aws_cloudwatch_dashboard" "order_system_complete" {
  dashboard_name = "${var.project_name}-complete-dashboard-${var.environment}"

  dashboard_body = jsonencode({
    widgets = [
      {
        type = "metric"
        properties = {
          metrics = [
            ["AWS/Lambda", "Invocations", { stat = "Sum" }],
            [".", "Errors", { stat = "Sum" }],
            [".", "Duration", { stat = "Average" }]
          ]
          period = 300
          stat   = "Average"
          region = var.aws_region
          title  = "Lambda Metrics - All Functions"
        }
      },
      {
        type = "metric"
        properties = {
          metrics = [
            ["AWS/SQS", "NumberOfMessagesSent", { stat = "Sum", label = "Messages Sent" }],
            [".", "NumberOfMessagesReceived", { stat = "Sum", label = "Messages Received" }],
            [".", "ApproximateNumberOfMessagesVisible", { stat = "Average", label = "Messages in Queue" }]
          ]
          period = 300
          stat   = "Sum"
          region = var.aws_region
          title  = "SQS Metrics - Inventory Queue"
        }
      },
      {
        type = "metric"
        properties = {
          metrics = [
            ["AWS/SNS", "NumberOfMessagesPublished", { stat = "Sum", label = "Messages Published" }],
            [".", "NumberOfNotificationsDelivered", { stat = "Sum", label = "Delivered" }],
            [".", "NumberOfNotificationsFailed", { stat = "Sum", label = "Failed" }]
          ]
          period = 300
          stat   = "Sum"
          region = var.aws_region
          title  = "SNS Metrics - Notifications"
        }
      },
      {
        type = "metric"
        properties = {
          metrics = [
            ["AWS/Events", "Invocations", { stat = "Sum", label = "Events Published" }],
            [".", "FailedInvocations", { stat = "Sum", label = "Failed Events" }]
          ]
          period = 300
          stat   = "Sum"
          region = var.aws_region
          title  = "EventBridge Metrics"
        }
      }
    ]
  })
}

###########################################
# CloudWatch Alarms for New Services
###########################################

# SQS Queue Depth Alarm
resource "aws_cloudwatch_metric_alarm" "sqs_queue_depth" {
  alarm_name          = "${var.project_name}-sqs-queue-depth-${var.environment}"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "ApproximateNumberOfMessagesVisible"
  namespace           = "AWS/SQS"
  period              = "300"
  statistic           = "Average"
  threshold           = "100"
  alarm_description   = "Alert when SQS queue depth exceeds 100 messages"
  treat_missing_data  = "notBreaching"

  dimensions = {
    QueueName = aws_sqs_queue.inventory_queue.name
  }
}

# DLQ Messages Alarm
resource "aws_cloudwatch_metric_alarm" "dlq_messages" {
  alarm_name          = "${var.project_name}-dlq-messages-${var.environment}"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "1"
  metric_name         = "ApproximateNumberOfMessagesVisible"
  namespace           = "AWS/SQS"
  period              = "60"
  statistic           = "Sum"
  threshold           = "0"
  alarm_description   = "Alert when messages appear in DLQ"
  treat_missing_data  = "notBreaching"

  dimensions = {
    QueueName = aws_sqs_queue.inventory_dlq.name
  }
}