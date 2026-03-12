**[Home](../README.md)** | **[Architecture](ARCHITECTURE.md)** | **[API](API.md)** | **[Deployment](QUICKSTART.md)** | **[Contributing](CONTRIBUTING.md)**

---
# API Documentation

## Overview

The Event-Driven Order Processing System provides a RESTful API for managing orders. All endpoints require authentication and are designed for high performance, scalability, and reliability.

**Base URL**: `https://{api-id}.execute-api.ap-south-1.amazonaws.com/dev`

**API Version**: v1  
**Content-Type**: `application/json`  
**Authentication**: API Key (x-api-key header)

---

## Table of Contents

- [Authentication](#authentication)
- [Rate Limiting](#rate-limiting)
- [Endpoints](#endpoints)
  - [Create Order](#create-order)
  - [Get All Orders](#get-all-orders)
  - [Get Order by ID](#get-order-by-id)
  - [Get Orders by User](#get-orders-by-user)
- [Data Models](#data-models)
- [Error Responses](#error-responses)
- [Code Examples](#code-examples)
- [Webhooks](#webhooks)
- [Testing](#testing)

---

## Authentication

All API requests require an API key passed in the `x-api-key` header.

### Obtaining an API Key

API keys are generated during infrastructure deployment via Terraform. To retrieve your API key:

```bash
# Using Terraform output
cd infrastructure/terraform
terraform output -raw api_key

# Using AWS CLI
aws apigateway get-api-keys --include-values --region ap-south-1
```

### Using the API Key

**Request Header:**
```
x-api-key: YOUR_API_KEY_HERE
```

**Example:**
```bash
curl -X GET "https://abc123.execute-api.ap-south-1.amazonaws.com/dev/orders" \
  -H "x-api-key: AbCdEfGh12345678"
```

### Security Best Practices

- ✅ Never commit API keys to version control
- ✅ Rotate API keys every 90 days
- ✅ Use environment variables for API keys
- ✅ Different keys for dev/staging/production
- ✅ Monitor API key usage in CloudWatch

---

## Rate Limiting

To ensure fair usage and system stability, the following rate limits are enforced:

| Limit Type | Value |
|------------|-------|
| **Requests per second** | 50 (steady state) |
| **Burst capacity** | 100 requests |
| **Daily quota** | 10,000 requests |

### Rate Limit Headers

API responses include rate limit information:

```
X-RateLimit-Limit: 10000
X-RateLimit-Remaining: 9850
X-RateLimit-Reset: 1633046400
```

### Rate Limit Exceeded Response

**Status Code**: `429 Too Many Requests`

```json
{
  "error": "Rate limit exceeded",
  "message": "You have exceeded the maximum number of requests per second. Please try again later.",
  "retryAfter": 60
}
```

---

## Endpoints

### Create Order

Create a new order and trigger inventory processing and notification workflows.

**Endpoint**: `POST /orders`

**Request Headers:**
```
Content-Type: application/json
x-api-key: YOUR_API_KEY
```

**Request Body:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| userId | string | Yes | Unique identifier for the user |
| items | array | Yes | Array of order items (min: 1) |
| items[].productId | string | Yes | Product SKU or identifier |
| items[].productName | string | Yes | Product display name |
| items[].quantity | number | Yes | Quantity ordered (min: 1) |
| items[].price | number | Yes | Unit price (min: 0) |
| shippingAddress | object | Yes | Delivery address |
| shippingAddress.street | string | Yes | Street address |
| shippingAddress.city | string | Yes | City name |
| shippingAddress.state | string | Yes | State/province |
| shippingAddress.zipCode | string | Yes | Postal code |
| shippingAddress.country | string | Yes | Country name |
| email | string | Yes | Customer email for notifications |
| phone | string | No | Customer phone number |
| notes | string | No | Special instructions (max: 500 chars) |

**Example Request:**

```json
POST /orders
Content-Type: application/json
x-api-key: AbCdEfGh12345678

{
  "userId": "user_12345",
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
    "street": "123 Cloud Street, Apt 4B",
    "city": "Bengaluru",
    "state": "Karnataka",
    "zipCode": "560001",
    "country": "India"
  },
  "email": "customer@example.com",
  "phone": "+91-9876543210",
  "notes": "Please deliver between 9 AM - 5 PM"
}
```

**Success Response:**

**Status Code**: `201 Created`

```json
{
  "message": "Order created successfully",
  "order": {
    "orderId": "ORD-a1b2c3d4e5f6",
    "userId": "user_12345",
    "status": "pending",
    "totalAmount": 65.00,
    "items": [
      {
        "productId": "PROD001",
        "productName": "AWS T-Shirt",
        "quantity": 2,
        "price": 25.00,
        "subtotal": 50.00
      },
      {
        "productId": "PROD002",
        "productName": "Terraform Mug",
        "quantity": 1,
        "price": 15.00,
        "subtotal": 15.00
      }
    ],
    "shippingAddress": {
      "street": "123 Cloud Street, Apt 4B",
      "city": "Bengaluru",
      "state": "Karnataka",
      "zipCode": "560001",
      "country": "India"
    },
    "email": "customer@example.com",
    "phone": "+91-9876543210",
    "notes": "Please deliver between 9 AM - 5 PM",
    "createdAt": "2025-10-09T14:32:15.123Z",
    "updatedAt": "2025-10-09T14:32:15.123Z"
  }
}
```

**Event Flow After Creation:**
1. Order saved to DynamoDB
2. OrderCreated event published to EventBridge
3. Inventory service checks stock (async, ~1-2 seconds)
4. Email notification sent (async, ~1-2 seconds)
5. Order status updated to "confirmed" if inventory available

---

### Get All Orders

Retrieve a paginated list of all orders.

**Endpoint**: `GET /orders`

**Request Headers:**
```
x-api-key: YOUR_API_KEY
```

**Query Parameters:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| limit | integer | No | 20 | Number of orders to return (max: 100) |
| lastKey | string | No | - | Pagination token from previous response |

**Example Request:**

```bash
GET /orders?limit=20&lastKey=eyJQSyI6Ik9SREVSI...
x-api-key: AbCdEfGh12345678
```

**Success Response:**

**Status Code**: `200 OK`

```json
{
  "orders": [
    {
      "orderId": "ORD-a1b2c3d4e5f6",
      "userId": "user_12345",
      "status": "confirmed",
      "totalAmount": 65.00,
      "items": [...],
      "shippingAddress": {...},
      "createdAt": "2025-10-09T14:32:15.123Z",
      "updatedAt": "2025-10-09T14:33:42.456Z"
    },
    {
      "orderId": "ORD-f6e5d4c3b2a1",
      "userId": "user_67890",
      "status": "pending",
      "totalAmount": 120.00,
      "items": [...],
      "shippingAddress": {...},
      "createdAt": "2025-10-09T14:30:08.789Z",
      "updatedAt": "2025-10-09T14:30:08.789Z"
    }
  ],
  "count": 20,
  "lastEvaluatedKey": "eyJQSyI6Ik9SREVSI..."
}
```

**Pagination:**

To retrieve the next page:
```bash
GET /orders?limit=20&lastKey=eyJQSyI6Ik9SREVSI...
```

If `lastEvaluatedKey` is not present in the response, you've reached the last page.

---

### Get Order by ID

Retrieve detailed information about a specific order.

**Endpoint**: `GET /orders/{orderId}`

**Request Headers:**
```
x-api-key: YOUR_API_KEY
```

**Path Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| orderId | string | Yes | Unique order identifier |

**Example Request:**

```bash
GET /orders/ORD-a1b2c3d4e5f6
x-api-key: AbCdEfGh12345678
```

**Success Response:**

**Status Code**: `200 OK`

```json
{
  "order": {
    "orderId": "ORD-a1b2c3d4e5f6",
    "userId": "user_12345",
    "status": "confirmed",
    "totalAmount": 65.00,
    "items": [
      {
        "productId": "PROD001",
        "productName": "AWS T-Shirt",
        "quantity": 2,
        "price": 25.00,
        "subtotal": 50.00
      },
      {
        "productId": "PROD002",
        "productName": "Terraform Mug",
        "quantity": 1,
        "price": 15.00,
        "subtotal": 15.00
      }
    ],
    "shippingAddress": {
      "street": "123 Cloud Street, Apt 4B",
      "city": "Bengaluru",
      "state": "Karnataka",
      "zipCode": "560001",
      "country": "India"
    },
    "email": "customer@example.com",
    "phone": "+91-9876543210",
    "notes": "Please deliver between 9 AM - 5 PM",
    "inventoryStatus": {
      "status": "available",
      "items": [
        {
          "productId": "PROD001",
          "available": true,
          "requestedQuantity": 2,
          "availableStock": 98
        },
        {
          "productId": "PROD002",
          "available": true,
          "requestedQuantity": 1,
          "availableStock": 49
        }
      ]
    },
    "createdAt": "2025-10-09T14:32:15.123Z",
    "updatedAt": "2025-10-09T14:33:42.456Z"
  }
}
```

---

### Get Orders by User

Retrieve all orders for a specific user.

**Endpoint**: `GET /orders/user/{userId}`

**Request Headers:**
```
x-api-key: YOUR_API_KEY
```

**Path Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| userId | string | Yes | Unique user identifier |

**Query Parameters:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| limit | integer | No | 20 | Number of orders to return (max: 100) |

**Example Request:**

```bash
GET /orders/user/user_12345?limit=10
x-api-key: AbCdEfGh12345678
```

**Success Response:**

**Status Code**: `200 OK`

```json
{
  "orders": [
    {
      "orderId": "ORD-a1b2c3d4e5f6",
      "userId": "user_12345",
      "status": "confirmed",
      "totalAmount": 65.00,
      "createdAt": "2025-10-09T14:32:15.123Z"
    },
    {
      "orderId": "ORD-z9y8x7w6v5u4",
      "userId": "user_12345",
      "status": "delivered",
      "totalAmount": 125.00,
      "createdAt": "2025-10-08T10:15:30.789Z"
    }
  ],
  "count": 2
}
```

**Note**: Results are sorted by creation date (most recent first).

---

## Data Models

### Order Object

| Field | Type | Description |
|-------|------|-------------|
| orderId | string | Unique order identifier (format: ORD-{12 hex chars}) |
| userId | string | Customer user ID |
| status | string | Order status: `pending`, `confirmed`, `pending_inventory`, `cancelled` |
| totalAmount | number | Total order amount (sum of all item subtotals) |
| items | array | Array of order items |
| shippingAddress | object | Delivery address details |
| email | string | Customer email address |
| phone | string | Customer phone number (optional) |
| notes | string | Special instructions (optional) |
| inventoryStatus | object | Inventory check results (populated after processing) |
| createdAt | string | ISO 8601 timestamp of order creation |
| updatedAt | string | ISO 8601 timestamp of last update |

### Order Item Object

| Field | Type | Description |
|-------|------|-------------|
| productId | string | Product SKU or identifier |
| productName | string | Product display name |
| quantity | number | Quantity ordered |
| price | number | Unit price at time of order |
| subtotal | number | quantity × price |

### Shipping Address Object

| Field | Type | Description |
|-------|------|-------------|
| street | string | Street address with apartment/unit number |
| city | string | City name |
| state | string | State or province |
| zipCode | string | Postal or ZIP code |
| country | string | Country name |

### Order Status Values

| Status | Description |
|--------|-------------|
| `pending` | Order created, waiting for inventory check |
| `confirmed` | Inventory confirmed, ready for fulfillment |
| `pending_inventory` | Some items not available in stock |
| `cancelled` | Order cancelled by user or system |

---

## Error Responses

### Error Response Format

All error responses follow this structure:

```json
{
  "error": "Error type",
  "message": "Human-readable error description",
  "details": "Additional context (optional)"
}
```

### HTTP Status Codes

| Code | Meaning | When Used |
|------|---------|-----------|
| 200 | OK | Successful GET request |
| 201 | Created | Successful POST (order created) |
| 400 | Bad Request | Invalid request data |
| 401 | Unauthorized | Missing or invalid API key |
| 404 | Not Found | Order ID doesn't exist |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Server-side error |
| 503 | Service Unavailable | System temporarily down |

### Common Error Examples

#### 400 Bad Request - Missing Required Field

```json
{
  "error": "Validation failed",
  "message": "Missing required field: userId"
}
```

#### 400 Bad Request - Invalid Data Type

```json
{
  "error": "Validation failed",
  "message": "Item 0: Quantity must be a positive number"
}
```

#### 400 Bad Request - Invalid JSON

```json
{
  "error": "Invalid JSON in request body"
}
```

#### 401 Unauthorized

```json
{
  "message": "Unauthorized"
}
```

#### 404 Not Found

```json
{
  "error": "Order not found: ORD-invalidid123"
}
```

#### 429 Too Many Requests

```json
{
  "error": "Rate limit exceeded",
  "message": "You have exceeded the maximum number of requests per second. Please try again later.",
  "retryAfter": 60
}
```

#### 500 Internal Server Error

```json
{
  "error": "Internal server error"
}
```

---

## Code Examples

### Python (using requests)

```python
import requests
import json

# Configuration
API_ENDPOINT = "https://abc123.execute-api.ap-south-1.amazonaws.com/dev"
API_KEY = "your-api-key-here"

headers = {
    "x-api-key": API_KEY,
    "Content-Type": "application/json"
}

# Create Order
def create_order():
    order_data = {
        "userId": "user_12345",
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
    
    response = requests.post(
        f"{API_ENDPOINT}/orders",
        headers=headers,
        json=order_data
    )
    
    if response.status_code == 201:
        order = response.json()['order']
        print(f"Order created: {order['orderId']}")
        return order
    else:
        print(f"Error: {response.status_code}")
        print(response.json())
        return None

# Get All Orders
def get_orders(limit=20):
    response = requests.get(
        f"{API_ENDPOINT}/orders",
        headers=headers,
        params={"limit": limit}
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"Retrieved {data['count']} orders")
        return data['orders']
    else:
        print(f"Error: {response.status_code}")
        return None

# Get Order by ID
def get_order(order_id):
    response = requests.get(
        f"{API_ENDPOINT}/orders/{order_id}",
        headers=headers
    )
    
    if response.status_code == 200:
        order = response.json()['order']
        print(f"Order status: {order['status']}")
        return order
    elif response.status_code == 404:
        print("Order not found")
        return None
    else:
        print(f"Error: {response.status_code}")
        return None

# Example usage
if __name__ == "__main__":
    # Create a new order
    new_order = create_order()
    
    if new_order:
        # Get the order details
        order = get_order(new_order['orderId'])
        
        # Get all orders
        orders = get_orders(limit=10)
```

### JavaScript (using fetch)

```javascript
const API_ENDPOINT = 'https://abc123.execute-api.ap-south-1.amazonaws.com/dev';
const API_KEY = 'your-api-key-here';

const headers = {
  'x-api-key': API_KEY,
  'Content-Type': 'application/json'
};

// Create Order
async function createOrder() {
  const orderData = {
    userId: 'user_12345',
    items: [
      {
        productId: 'PROD001',
        productName: 'AWS T-Shirt',
        quantity: 2,
        price: 25.00
      }
    ],
    shippingAddress: {
      street: '123 Cloud Street',
      city: 'Bengaluru',
      state: 'Karnataka',
      zipCode: '560001',
      country: 'India'
    },
    email: 'customer@example.com'
  };

  try {
    const response = await fetch(`${API_ENDPOINT}/orders`, {
      method: 'POST',
      headers: headers,
      body: JSON.stringify(orderData)
    });

    if (response.ok) {
      const data = await response.json();
      console.log('Order created:', data.order.orderId);
      return data.order;
    } else {
      const error = await response.json();
      console.error('Error:', error);
      return null;
    }
  } catch (error) {
    console.error('Request failed:', error);
    return null;
  }
}

// Get All Orders
async function getOrders(limit = 20) {
  try {
    const response = await fetch(
      `${API_ENDPOINT}/orders?limit=${limit}`,
      { headers: headers }
    );

    if (response.ok) {
      const data = await response.json();
      console.log(`Retrieved ${data.count} orders`);
      return data.orders;
    } else {
      console.error('Error:', response.status);
      return null;
    }
  } catch (error) {
    console.error('Request failed:', error);
    return null;
  }
}

// Get Order by ID
async function getOrder(orderId) {
  try {
    const response = await fetch(
      `${API_ENDPOINT}/orders/${orderId}`,
      { headers: headers }
    );

    if (response.ok) {
      const data = await response.json();
      console.log('Order status:', data.order.status);
      return data.order;
    } else if (response.status === 404) {
      console.log('Order not found');
      return null;
    } else {
      console.error('Error:', response.status);
      return null;
    }
  } catch (error) {
    console.error('Request failed:', error);
    return null;
  }
}

// Example usage
(async () => {
  const order = await createOrder();
  if (order) {
    await getOrder(order.orderId);
    await getOrders(10);
  }
})();
```

### cURL

```bash
# Set variables
export API_ENDPOINT="https://abc123.execute-api.ap-south-1.amazonaws.com/dev"
export API_KEY="your-api-key-here"

# Create Order
curl -X POST "${API_ENDPOINT}/orders" \
  -H "x-api-key: ${API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{
    "userId": "user_12345",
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
  }'

# Get All Orders
curl -X GET "${API_ENDPOINT}/orders?limit=20" \
  -H "x-api-key: ${API_KEY}"

# Get Order by ID
curl -X GET "${API_ENDPOINT}/orders/ORD-a1b2c3d4e5f6" \
  -H "x-api-key: ${API_KEY}"

# Get Orders by User
curl -X GET "${API_ENDPOINT}/orders/user/user_12345" \
  -H "x-api-key: ${API_KEY}"
```

---

## Webhooks

### Future Feature: Webhook Notifications

*Currently in development. Will notify your system of order status changes.*

Planned webhook events:
- `order.created`
- `order.confirmed`
- `order.inventory_updated`
- `order.notification_sent`
- `order.cancelled`

**Stay tuned for updates!**

---

## Testing

### Using Postman

1. **Import Collection**
   - Download: [Postman Collection](../tests/postman_collection.json)
   - Import into Postman

2. **Configure Environment**
   ```json
   {
     "api_endpoint": "https://abc123.execute-api.ap-south-1.amazonaws.com/dev",
     "api_key": "your-api-key-here"
   }
   ```

3. **Run Tests**
   - Select collection
   - Click "Run" for automated testing

### Integration Tests

```bash
# Run integration tests
cd tests/integration
export API_ENDPOINT="your-endpoint"
export API_KEY="your-api-key"
pytest -v
```

### Load Testing

```bash
# Run load tests (1000 requests)
cd scripts
python load_test.py --endpoint $API_ENDPOINT --api-key $API_KEY --requests 1000 --concurrency 50
```

---

## Support

**Issues or Questions?**
- **GitHub Issues**: [github.com/KislayaSrivastava/event-driven-order-system/issues](https://github.com/KislayaSrivastava/event-driven-order-system/issues)
- **Email**: kislaya.srivastava@gmail.com
- **LinkedIn**: [linkedin.com/in/kislaya-srivastava](https://linkedin.com/in/kislaya-srivastava)

---

## Changelog

### v1.0.0 (2025-10-09)
- Initial API release
- Create Order endpoint
- Get Orders endpoints (all, by ID, by user)
- API key authentication
- Rate limiting
- Comprehensive error handling

---

**Last Updated**: October 2025  
**API Version**: v1.0.0  
**Author**: Kislaya Srivastava | AWS Certified Solutions Architect

---

**Documentation**: [Home](../README.md) • [Architecture](ARCHITECTURE.md) • [API](API.md) • [Deployment](QUICKSTART.md) • [Contributing](CONTRIBUTING.md)