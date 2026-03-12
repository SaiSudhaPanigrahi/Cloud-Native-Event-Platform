# Event-Driven Order Processing System

![AWS](https://img.shields.io/badge/AWS-Serverless-FF9900?logo=amazon-aws)
![Terraform](https://img.shields.io/badge/IaC-Terraform-7B42BC?logo=terraform)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python)
![Architecture](https://img.shields.io/badge/Architecture-Event--Driven-green)
![License](https://img.shields.io/badge/License-MIT-blue.svg)

![GitHub stars](https://img.shields.io/github/stars/KislayaSrivastava/event-driven-order-system?style=social)
![GitHub forks](https://img.shields.io/github/forks/KislayaSrivastava/event-driven-order-system?style=social)
![GitHub issues](https://img.shields.io/github/issues/KislayaSrivastava/event-driven-order-system)
![GitHub last commit](https://img.shields.io/github/last-commit/KislayaSrivastava/event-driven-order-system)

## 🎯 Overview

A production-ready, event-driven microservices architecture built on AWS, demonstrating enterprise-grade order processing with real-time inventory management and automated notifications. This project showcases modern cloud architecture patterns, serverless computing, and Infrastructure as Code best practices.

**Built by**: [Kislaya Srivastava](https://linkedin.com/in/kislaya-srivastava) | AWS Certified Solutions Architect

### 🏆 Key Highlights

- **Event-Driven Architecture**: Decoupled microservices communicating via EventBridge, SQS, and SNS
- **100% Serverless**: Zero infrastructure management, automatic scaling from 0 to 1000s of requests
- **Cost Optimized**: Pay-per-use model with estimated monthly cost under $5 for low-medium traffic
- **Production Ready**: Comprehensive error handling, monitoring, alerting, and distributed tracing
- **Infrastructure as Code**: Complete Terraform automation with modular, reusable components
- **Enterprise Patterns**: CQRS, Event Sourcing, Saga pattern for distributed transactions

## 📐 Architecture

### High-Level Architecture

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │ HTTPS
       ▼
┌─────────────────┐
│  API Gateway    │ ← API Key Auth
└────────┬────────┘
         │
         ▼
┌──────────────────┐      ┌─────────────────┐
│  Order Service   │─────→│  DynamoDB       │
│    (Lambda)      │      │  Orders Table   │
└────────┬─────────┘      └─────────────────┘
         │
         │ Publishes Event
         ▼
┌──────────────────┐
│   EventBridge    │
│   (Event Bus)    │
└────┬────────┬────┘
     │        │
     │        └──────────────┐
     ▼                       ▼
┌─────────────┐      ┌──────────────┐
│  SQS Queue  │      │  SNS Topic   │
│ (Inventory) │      │(Notification)│
└──────┬──────┘      └──────┬───────┘
       │                    │
       ▼                    ▼
┌──────────────┐    ┌────────────────┐
│  Inventory   │    │  Notification  │
│   Service    │    │    Service     │
│  (Lambda)    │    │   (Lambda)     │
└──────┬───────┘    └────────┬───────┘
       │                     │
       ▼                     ▼
┌──────────────┐    ┌────────────────┐
│  DynamoDB    │    │   Amazon SES   │
│  Inventory   │    │     Email      │
└──────────────┘    └────────────────┘
```

### Components

#### **API Gateway**
- RESTful API endpoints with request validation
- API key authentication for security
- Request/response transformation
- Throttling and rate limiting (100 requests/second)
- CORS enabled for web clients

#### **Order Service (Lambda)**
- **Create Order**: Validates input, stores in DynamoDB, publishes event
- **Get Orders**: Retrieves all orders with pagination
- **Get Order by ID**: Fetches specific order details
- Written in Python 3.11 with comprehensive error handling

#### **Inventory Service (Lambda)**
- Triggered by SQS queue (asynchronous)
- Checks product availability
- Updates inventory levels
- Handles concurrent inventory updates with optimistic locking
- Dead Letter Queue for failed processing

#### **Notification Service (Lambda)**
- Triggered by SNS topic (fan-out pattern)
- Sends order confirmation emails via Amazon SES
- Supports multiple notification channels (email, SMS future)
- Idempotent processing to prevent duplicate notifications

#### **EventBridge**
- Central event bus for order events
- Event routing based on order status
- Event archive for replay capabilities
- Schema registry for event validation

#### **DynamoDB Tables**
- **Orders Table**: Single-table design with GSI for user queries
- **Inventory Table**: Product catalog with stock levels
- Point-in-time recovery enabled
- On-demand billing for cost optimization

#### **Observability**
- **CloudWatch Logs**: Centralized logging for all Lambda functions
- **CloudWatch Metrics**: Custom business metrics (orders/min, inventory levels)
- **X-Ray Tracing**: Distributed tracing across services
- **CloudWatch Dashboards**: Real-time visualization
- **CloudWatch Alarms**: Automated alerting on errors and thresholds

## 🎨 Architecture Decisions

### Why Event-Driven Architecture?

**Traditional Synchronous Issues:**
- Tight coupling between services
- Cascade failures
- Difficult to scale independently
- Hard to add new features without modifying existing services

**Event-Driven Benefits:**
- **Loose Coupling**: Services don't know about each other
- **Scalability**: Each service scales independently
- **Resilience**: Failures isolated to single service
- **Extensibility**: Easy to add new event consumers
- **Async Processing**: Non-blocking operations improve user experience

### Why Serverless?

- **Zero Operational Overhead**: No servers to manage, patch, or monitor
- **Automatic Scaling**: Scales from 0 to thousands of concurrent executions
- **Pay-Per-Use**: Only pay for actual compute time (100ms granularity)
- **Built-in HA**: AWS manages redundancy across availability zones
- **Focus on Code**: Spend time on business logic, not infrastructure

### Cost Analysis

**Estimated Monthly Cost (1000 orders/day)**

| Service | Usage | Monthly Cost |
|---------|-------|--------------|
| Lambda | 90K invocations, 512MB, 1s avg | $1.20 |
| API Gateway | 30K requests | $0.11 |
| DynamoDB | On-demand, 90K reads, 30K writes | $2.50 |
| EventBridge | 30K events | $0.03 |
| SQS | 30K messages | $0.01 |
| SNS | 30K notifications | $0.02 |
| CloudWatch | Logs & metrics | $1.00 |
| **Total** | | **~$4.87/month** |

*First 12 months: Most services covered by AWS Free Tier*

### Design Patterns Implemented

1. **CQRS (Command Query Responsibility Segregation)**
   - Separate write (create order) and read (get orders) operations
   - Optimized data models for each operation

2. **Event Sourcing**
   - All state changes captured as events
   - Complete audit trail of order lifecycle
   - Ability to replay events for debugging

3. **Saga Pattern**
   - Distributed transaction management
   - Compensating transactions on failure
   - Order → Inventory → Notification workflow

4. **Dead Letter Queue (DLQ)**
   - Failed messages moved to DLQ for analysis
   - Prevents message loss
   - Manual/automated retry mechanisms

## 📂 Project Structure

```
event-driven-order-system/
├── README.md
├── LICENSE
├── .gitignore
├── architecture.png
│
├── infrastructure/
│   └── terraform/
│       ├── main.tf                 # Root module
│       ├── variables.tf            # Input variables
│       ├── outputs.tf              # Output values
│       ├── backend.tf              # State management
│       ├── terraform.tfvars.example
│       ├── modules/
│       │   ├── api_gateway/       # API Gateway module
│       │   ├── lambda/            # Lambda module
│       │   ├── dynamodb/          # DynamoDB module
│       │   ├── eventbridge/       # EventBridge module
│       │   └── monitoring/        # CloudWatch module
│       └── environments/
│           ├── dev/               # Dev environment config
│           └── prod/              # Prod environment config
│
├── src/
│   ├── services/
│   │   ├── order-service/
│   │   │   └── functions/
│   │   │       ├── create_order/
│   │   │       │   ├── lambda_function.py
│   │   │       │   └── requirements.txt
│   │   │       ├── get_orders/
│   │   │       │   ├── lambda_function.py
│   │   │       │   └── requirements.txt
│   │   │       └── get_order_by_id/
│   │   │           ├── lambda_function.py
│   │   │           └── requirements.txt
│   │   │
│   │   ├── inventory-service/
│   │   │   └── functions/
│   │   │       ├── check_inventory/
│   │   │       │   ├── lambda_function.py
│   │   │       │   └── requirements.txt
│   │   │       └── update_inventory/
│   │   │           ├── lambda_function.py
│   │   │           └── requirements.txt
│   │   │
│   │   └── notification-service/
│   │       └── functions/
│   │           └── send_notification/
│   │               ├── lambda_function.py
│   │               └── requirements.txt
│   │
│   └── layers/
│       └── python/
│           └── lib/
│               └── python3.11/
│                   └── site-packages/
│
├── tests/
│   ├── unit/                      # Unit tests for Lambda
│   ├── integration/               # API integration tests
│   └── load/                      # Load testing scripts
│
├── scripts/
│   ├── deploy.sh                  # Deployment script
│   ├── test_api.sh               # API testing script
│   ├── seed_inventory.py         # Seed inventory data
│   └── load_test.py              # Load testing tool
│
├── .github/
│   └── workflows/
│       ├── terraform-plan.yml    # PR validation
│       └── terraform-apply.yml   # Deployment pipeline
│
└── docs/
    ├── API.md                    # API documentation
    ├── ARCHITECTURE.md           # Architecture deep dive
    ├── DEPLOYMENT.md             # Deployment guide
    └── diagrams/                 # Architecture diagrams
```

## 🚀 Quick Start

### Prerequisites

- AWS Account with appropriate IAM permissions
- AWS CLI configured (`aws configure`)
- Terraform >= 1.5.0
- Python >= 3.11
- Git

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

## 🚀 Future Enhancements

- [ ] Add WebSocket API for real-time order updates
- [ ] Implement Step Functions for complex order workflows
- [ ] Add Cognito for user authentication and authorization
- [ ] Multi-region deployment with Route53 failover
- [ ] Implement GraphQL API using AWS AppSync
- [ ] Add ML-based fraud detection using SageMaker
- [ ] Implement order recommendation engine
- [ ] Add payment gateway integration (Stripe/Razorpay)
- [ ] Implement order tracking with real-time location updates
- [ ] Add comprehensive chaos engineering tests

## 📚 Additional Resources

- [AWS Well-Architected Framework](https://aws.amazon.com/architecture/well-architected/)
- [Serverless Architectures on AWS](https://aws.amazon.com/serverless/)
- [Event-Driven Architecture Patterns](https://aws.amazon.com/event-driven-architecture/)
- [Terraform AWS Provider Documentation](https://registry.terraform.io/providers/hashicorp/aws/latest/docs)

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 👤 Author

**Kislaya Srivastava**
- LinkedIn: [linkedin.com/in/kislaya-srivastava](https://linkedin.com/in/kislaya-srivastava)
- GitHub: [github.com/KislayaSrivastava](https://github.com/KislayaSrivastava)
- Email: kislaya.srivastava@gmail.com
- Portfolio: [www.kislaya.org](https://www.kislaya.org)

## 🙏 Acknowledgments

- Inspired by real-world e-commerce order processing systems
- AWS architecture patterns and best practices
- Epicor Software Corporation - Enterprise ERP experience
- AWS Solutions Architect certification training

---

**⭐ If you find this project useful, please consider giving it a star on GitHub!**

*Built with ❤️ using AWS Serverless Technologies*# Event-Driven Order Processing System
