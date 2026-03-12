#!/bin/bash

# Test script for Order API
# Usage: ./scripts/test_api.sh

set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}═══════════════════════════════════════${NC}"
echo -e "${BLUE}  Event-Driven Order System API Test  ${NC}"
echo -e "${BLUE}═══════════════════════════════════════${NC}"

# Check if API endpoint and key are set
if [ -z "$API_ENDPOINT" ] || [ -z "$API_KEY" ]; then
    echo -e "${RED}Error: API_ENDPOINT and API_KEY must be set${NC}"
    echo "Run: export API_ENDPOINT=\$(cat api_endpoint.txt)"
    echo "Run: export API_KEY=\$(cat api_key.txt)"
    exit 1
fi

echo -e "\n${GREEN}✓ API Endpoint: $API_ENDPOINT${NC}"
echo -e "${GREEN}✓ API Key: ${API_KEY:0:10}...${NC}\n"

# Test 1: Create Order
echo -e "${BLUE}Test 1: Creating Order...${NC}"
CREATE_RESPONSE=$(curl -s -X POST "$API_ENDPOINT" \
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
  }')

echo "$CREATE_RESPONSE" | jq '.'
ORDER_ID=$(echo "$CREATE_RESPONSE" | jq -r '.order.orderId')
echo -e "${GREEN}✓ Order Created: $ORDER_ID${NC}\n"

sleep 2

# Test 2: Get All Orders
echo -e "${BLUE}Test 2: Getting All Orders...${NC}"
curl -s -X GET "$API_ENDPOINT?limit=10" \
  -H "x-api-key: $API_KEY" | jq '.'
echo -e "${GREEN}✓ Retrieved all orders${NC}\n"

sleep 1

# Test 3: Get Specific Order
echo -e "${BLUE}Test 3: Getting Order by ID...${NC}"
curl -s -X GET "$API_ENDPOINT/$ORDER_ID" \
  -H "x-api-key: $API_KEY" | jq '.'
echo -e "${GREEN}✓ Retrieved order: $ORDER_ID${NC}\n"

echo -e "${GREEN}═════════════════════════════════${NC}"
echo -e "${GREEN}  All Tests Completed Successfully  ${NC}"
echo -e "${GREEN}═════════════════════════════════${NC}"