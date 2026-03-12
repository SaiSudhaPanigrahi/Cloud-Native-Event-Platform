**[Home](../README.md)** | **[Architecture](ARCHITECTURE.md)** | **[API](API.md)** | **[Deployment](QUICKSTART.md)** | **[Contributing](CONTRIBUTING.md)**

# System Installation
This document provides a comprehensive technical deep dive into the Event-Driven Order Processing System architecture. The system demonstrates production-grade serverless microservices using AWS, showcasing event-driven design patterns, asynchronous processing, and Infrastructure as Code best practices.

### Prerequisites

- AWS Account with appropriate IAM permissions
- AWS CLI configured (`aws configure`)
- Terraform >= 1.5.0
- Python >= 3.11
- Git
- Boto3 

### Installation

**1. Clone the Repository**

```bash
git clone https://github.com/KislayaSrivastava/event-driven-order-system.git
cd event-driven-order-system
```

**2. Configure Terraform Variables**

```bash
cd infrastructure/terraform
cp terraform.tfvars.example terraform.tfvars
nano terraform.tfvars  # Edit with your values
```

**3. Deploy Infrastructure**

```bash
# Initialize Terraform
terraform init

# Review planned changes
terraform plan

# Deploy to AWS
terraform apply

# Save outputs for testing
terraform output -raw api_endpoint > ../../api_endpoint.txt
terraform output -raw api_key > ../../api_key.txt
```

**4. Seed Inventory Data**

```bash
cd ../..
python3 scripts/seed_inventory.py
```

**5. Test the API**

```bash
# Export variables
export API_ENDPOINT=$(cat api_endpoint.txt)
export API_KEY=$(cat api_key.txt)

# Create an order
curl -X POST "${API_ENDPOINT}/orders" \
  -H "x-api-key: ${API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{
    "userId": "user123",
    "items": [
      {
        "productId": "PROD001",
        "productName": "AWS T-Shirt",
        "quantity": 2,
        "price": 25.00
      }
    ],
    "shippingAddress": {
      "street": "123 Cloud Street",
      "city": "Bengaluru",
      "state": "Karnataka",
      "zipCode": "560001",
      "country": "India"
    }
  }'

# Get all orders
curl -X GET "${API_ENDPOINT}/orders" \
  -H "x-api-key: ${API_KEY}"

# Get specific order
curl -X GET "${API_ENDPOINT}/orders/{orderId}" \
  -H "x-api-key: ${API_KEY}"
```

## 📡 API Documentation

### Endpoints

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/orders` | Create new order | Yes |
| GET | `/orders` | List all orders (paginated) | Yes |
| GET | `/orders/{orderId}` | Get specific order | Yes |
| GET | `/orders/user/{userId}` | Get user's orders | Yes |

### Create Order

**Request:**
```json
POST /orders
Content-Type: application/json
x-api-key: YOUR_API_KEY

{
  "userId": "user123",
  "items": [
    {
      "productId": "PROD001",
      "productName": "AWS T-Shirt",
      "quantity": 2,
      "price": 25.00
    }
  ],
  "shippingAddress": {
    "street": "123 Cloud Street",
    "city": "Bengaluru",
    "state": "Karnataka",
    "zipCode": "560001",
    "country": "India"
  },
  "email": "customer@example.com"
}
```

**Response: 201 Created**
```json
{
  "orderId": "ORD-abc123def456",
  "userId": "user123",
  "status": "pending",
  "totalAmount": 50.00,
  "items": [...],
  "shippingAddress": {...},
  "createdAt": "2025-10-08T10:30:00Z",
  "updatedAt": "2025-10-08T10:30:00Z"
}
```

### Get Orders

**Request:**
```
GET /orders?limit=20&lastKey=abc123
x-api-key: YOUR_API_KEY
```

**Response: 200 OK**
```json
{
  "orders": [...],
  "lastEvaluatedKey": "xyz789",
  "count": 20
}
```

## 🔐 Security

- **API Authentication**: All endpoints require API key authentication
- **Encryption at Rest**: DynamoDB tables encrypted with AWS KMS
- **Encryption in Transit**: TLS 1.2+ for all API communications
- **IAM Least Privilege**: Lambda functions have minimal required permissions
- **Secrets Management**: API keys stored in AWS Secrets Manager
- **Input Validation**: Request validation at API Gateway level
- **SQL Injection Prevention**: NoSQL database (DynamoDB) prevents SQL injection
- **DDoS Protection**: AWS Shield Standard enabled by default
- **Rate Limiting**: API throttling prevents abuse

## 📊 Monitoring & Observability

### CloudWatch Dashboards

Access the dashboard: AWS Console → CloudWatch → Dashboards → `order-system-dashboard`

**Metrics Tracked:**
- Orders created per minute
- Average order processing time
- Lambda invocation count and errors
- API Gateway 4xx/5xx errors
- DynamoDB read/write capacity
- SQS queue depth

### Alarms Configured

- Lambda error rate > 5%
- API Gateway 5xx errors > 10 in 5 minutes
- SQS queue age > 15 minutes
- DynamoDB throttling events

### X-Ray Tracing

Enable detailed tracing:
```bash
aws xray get-trace-summaries --start-time $(date -u -d '1 hour ago' +%s) --end-time $(date +%s)
```

### Logs

```bash
# Order Service logs
aws logs tail /aws/lambda/order-service-create-order --follow

# Inventory Service logs
aws logs tail /aws/lambda/inventory-service-check --follow

# Notification Service logs
aws logs tail /aws/lambda/notification-service-send --follow
```

## 🧪 Testing

### Unit Tests

```bash
cd tests/unit
pip install -r requirements.txt
pytest -v --cov=../../src
```

### Integration Tests

```bash
cd tests/integration
export API_ENDPOINT="your-api-endpoint"
export API_KEY="your-api-key"
pytest -v
```

### Load Testing

```bash
cd scripts
python load_test.py --endpoint $API_ENDPOINT --api-key $API_KEY --requests 1000 --concurrency 50
```

**Expected Results:**
- Throughput: 100+ requests/second
- P50 Latency: < 100ms
- P99 Latency: < 500ms
- Error Rate: < 1%

## 🔄 CI/CD Pipeline

### GitHub Actions Workflows

**On Pull Request:**
- Terraform validation and formatting check
- Security scanning with Checkov
- Unit tests execution
- Cost estimation with Infracost

**On Merge to Main:**
- Automated deployment to dev environment
- Integration tests
- Smoke tests

**On Tag (v*.*.*):**
- Production deployment
- Full test suite
- Performance benchmarks

### Manual Deployment

```bash
cd infrastructure/terraform

# Plan changes
terraform plan -out=tfplan

# Apply changes
terraform apply tfplan

# Destroy (when needed)
terraform destroy
```

## 🐛 Troubleshooting

### Common Issues

**Issue**: Lambda timeout errors
```bash
# Check Lambda logs
aws logs tail /aws/lambda/order-service-create-order --since 1h

# Solution: Increase timeout in terraform variables
```

**Issue**: DynamoDB throttling
```bash
# Check metrics
aws cloudwatch get-metric-statistics --namespace AWS/DynamoDB \
  --metric-name ThrottledRequests --dimensions Name=TableName,Value=orders-table

# Solution: Switch to provisioned capacity or increase on-demand capacity
```

**Issue**: SQS messages stuck in queue
```bash
# Check queue attributes
aws sqs get-queue-attributes --queue-url $QUEUE_URL --attribute-names All

# Check DLQ for failed messages
aws sqs receive-message --queue-url $DLQ_URL

# Solution: Review inventory Lambda logs for errors
```

**Documentation**: [Home](../README.md) • [Architecture](ARCHITECTURE.md) • [API](API.md) • [Deployment](QUICKSTART.md) • [Contributing](CONTRIBUTING.md)