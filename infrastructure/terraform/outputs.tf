output "api_endpoint" {
  description = "API Gateway endpoint URL"
  value       = "${aws_api_gateway_stage.order_api.invoke_url}/orders"
}

output "api_gateway_url" {
  description = "Full API Gateway base URL"
  value       = aws_api_gateway_stage.order_api.invoke_url
}

output "api_key" {
  description = "API Gateway API Key (SENSITIVE - Store securely)"
  value       = aws_api_gateway_api_key.order_api.value
  sensitive   = true
}

output "api_id" {
  description = "API Gateway REST API ID"
  value       = aws_api_gateway_rest_api.order_api.id
}

output "orders_table_name" {
  description = "DynamoDB Orders table name"
  value       = aws_dynamodb_table.orders.name
}

output "orders_table_arn" {
  description = "DynamoDB Orders table ARN"
  value       = aws_dynamodb_table.orders.arn
}

output "inventory_table_name" {
  description = "DynamoDB Inventory table name"
  value       = aws_dynamodb_table.inventory.name
}

output "event_bus_name" {
  description = "EventBridge Event Bus name"
  value       = aws_cloudwatch_event_bus.order_events.name
}

output "event_bus_arn" {
  description = "EventBridge Event Bus ARN"
  value       = aws_cloudwatch_event_bus.order_events.arn
}

output "create_order_function_name" {
  description = "Create Order Lambda function name"
  value       = aws_lambda_function.create_order.function_name
}

output "create_order_function_arn" {
  description = "Create Order Lambda function ARN"
  value       = aws_lambda_function.create_order.arn
}

output "get_orders_function_name" {
  description = "Get Orders Lambda function name"
  value       = aws_lambda_function.get_orders.function_name
}

output "cloudwatch_dashboard_name" {
  description = "CloudWatch Dashboard name"
  value       = aws_cloudwatch_dashboard.order_system.dashboard_name
}

output "cloudwatch_dashboard_url" {
  description = "CloudWatch Dashboard URL"
  value       = "https://${var.aws_region}.console.aws.amazon.com/cloudwatch/home?region=${var.aws_region}#dashboards:name=${aws_cloudwatch_dashboard.order_system.dashboard_name}"
}

output "region" {
  description = "AWS region where resources are deployed"
  value       = var.aws_region
}

output "environment" {
  description = "Deployment environment"
  value       = var.environment
}

# Commands to test the API
output "test_commands" {
  description = "Commands to test the API"
  value       = <<-EOT
    ########################
    # Export API Credentials
    ########################
    export API_ENDPOINT="${aws_api_gateway_stage.order_api.invoke_url}/orders"
    export API_KEY="${aws_api_gateway_api_key.order_api.value}"
    
    ########################
    # Create Order
    ########################
    curl -X POST "$API_ENDPOINT" \
      -H "x-api-key: $API_KEY" \
      -H "Content-Type: application/json" \
      -d '{
        "userId": "user123",
        "items": [
          {
            "productId": "PROD001",
            "productName": "AWS T-Shirt",
            "quantity": 2,
            "price": 25.00
          },
          {
            "productId": "PROD002",
            "productName": "Terraform Mug",
            "quantity": 1,
            "price": 15.00
          }
        ],
        "shippingAddress": {
          "street": "123 Cloud Street",
          "city": "Bengaluru",
          "state": "Karnataka",
          "zipCode": "560001",
          "country": "India"
        },
        "email": "kislaya.srivastava@gmail.com"
      }'
    
    ########################
    # Get All Orders
    ########################
    curl -X GET "$API_ENDPOINT" \
      -H "x-api-key: $API_KEY"
    
    ########################
    # Get Specific Order (replace ORDER_ID)
    ########################
    curl -X GET "$API_ENDPOINT/ORDER_ID" \
      -H "x-api-key: $API_KEY"
    
    ########################
    # View Lambda Logs
    ########################
    aws logs tail /aws/lambda/${aws_lambda_function.create_order.function_name} --follow
    
    ########################
    # View CloudWatch Dashboard
    ########################
    echo "Dashboard URL: https://${var.aws_region}.console.aws.amazon.com/cloudwatch/home?region=${var.aws_region}#dashboards:name=${aws_cloudwatch_dashboard.order_system.dashboard_name}"
  EOT
  sensitive   = true
}

output "summary" {
  description = "Deployment summary"
  value = {
    api_endpoint          = "${aws_api_gateway_stage.order_api.invoke_url}/orders"
    orders_table          = aws_dynamodb_table.orders.name
    inventory_table       = aws_dynamodb_table.inventory.name
    event_bus             = aws_cloudwatch_event_bus.order_events.name
    create_order_function = aws_lambda_function.create_order.function_name
    get_orders_function   = aws_lambda_function.get_orders.function_name
    cloudwatch_dashboard  = aws_cloudwatch_dashboard.order_system.dashboard_name
    environment           = var.environment
    region                = var.aws_region
  }
}


# SQS Outputs
output "inventory_queue_url" {
  description = "Inventory SQS Queue URL"
  value       = aws_sqs_queue.inventory_queue.url
}

output "inventory_dlq_url" {
  description = "Inventory Dead Letter Queue URL"
  value       = aws_sqs_queue.inventory_dlq.url
}

# SNS Outputs
output "sns_topic_arn" {
  description = "Order Notifications SNS Topic ARN"
  value       = aws_sns_topic.order_notifications.arn
}

# Lambda Outputs
output "inventory_service_function_name" {
  description = "Inventory Service Lambda function name"
  value       = aws_lambda_function.inventory_service.function_name
}

output "notification_service_function_name" {
  description = "Notification Service Lambda function name"
  value       = aws_lambda_function.notification_service.function_name
}

# EventBridge Outputs
output "eventbridge_rule_inventory" {
  description = "EventBridge rule for inventory processing"
  value       = aws_cloudwatch_event_rule.order_to_inventory.name
}

output "eventbridge_rule_notification" {
  description = "EventBridge rule for notifications"
  value       = aws_cloudwatch_event_rule.order_to_notification.name
}