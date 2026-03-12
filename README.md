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

## Overview

A production-ready, event-driven microservices architecture built on AWS, demonstrating enterprise-grade order processing with real-time inventory management and automated notifications. This project showcases modern cloud architecture patterns, serverless computing, and Infrastructure as Code best practices.

**Built by**: [Kislaya Srivastava](https://linkedin.com/in/kislaya-srivastava) | AWS Certified Solutions Architect

### Key Highlights

- **Event-Driven Architecture**: Decoupled microservices communicating via EventBridge, SQS, and SNS
- **100% Serverless**: Zero infrastructure management, automatic scaling from 0 to 1000s of requests
- **Cost Optimized**: Pay-per-use model with estimated monthly cost under $5 for low-medium traffic
- **Production Ready**: Comprehensive error handling, monitoring, alerting, and distributed tracing
- **Infrastructure as Code**: Complete Terraform automation with modular, reusable components
- **Enterprise Patterns**: CQRS, Event Sourcing, Saga pattern for distributed transactions

## Architecture

![Architecture](docs/architecture-diagram.png)

**Event Flow:**
1. User → API Gateway → Lambda
2. Lambda → DynamoDB + EventBridge
3. EventBridge → SQS (Inventory) + SNS (Notification)
4. Async processing updates order status
5. Email confirmation sent via SES

**Detailed Architecture**: 
See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for design decisions, security, cost analysis, and performance characteristics.

## Features
- Event-driven microservices architecture
- 100% serverless (AWS Lambda)
- Infrastructure as Code (Terraform)
- Real-time inventory management
- Automated email notifications
- Comprehensive monitoring

## Tech Stack
- Python 3.11
- Terraform
- AWS: Lambda, API Gateway, DynamoDB, EventBridge, SQS, SNS, SES, CloudWatch

## Project Structure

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

## Quick Start

See [QUICKSTART.md](docs/QUICKSTART.md) for the prerequisites, installation and testing of the code. 

## API Documentation
See [API.md](docs/API.md)

## Contributing
See [CONTRIBUTING.md](docs/CONTRIBUTING.md)

## ChangeLog
See [CHANGELOG.md](docs/CHANGELOG.md)

## Additional Resources

- [AWS Well-Architected Framework](https://aws.amazon.com/architecture/well-architected/)
- [Serverless Architectures on AWS](https://aws.amazon.com/serverless/)
- [Event-Driven Architecture Patterns](https://aws.amazon.com/event-driven-architecture/)
- [Terraform AWS Provider Documentation](https://registry.terraform.io/providers/hashicorp/aws/latest/docs)

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Author

**Kislaya Srivastava**
- LinkedIn: [linkedin.com/in/kislaya-srivastava](https://linkedin.com/in/kislaya-srivastava)
- GitHub: [github.com/KislayaSrivastava](https://github.com/KislayaSrivastava)
- Email: kislaya.srivastava@gmail.com
- Portfolio: [www.kislaya.org](https://www.kislaya.org)