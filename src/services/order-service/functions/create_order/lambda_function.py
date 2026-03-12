"""
Order Service - Create Order Lambda Function
Handles POST /orders endpoint with event publishing to EventBridge
"""
import json
import os
import uuid
from datetime import datetime
from decimal import Decimal
import boto3
from botocore.exceptions import ClientError

# Initialize AWS clients
dynamodb = boto3.resource('dynamodb')
eventbridge = boto3.client('events')

# Environment variables
ORDERS_TABLE_NAME = os.environ.get('ORDERS_TABLE_NAME')
EVENT_BUS_NAME = os.environ.get('EVENT_BUS_NAME', 'default')

orders_table = dynamodb.Table(ORDERS_TABLE_NAME)


class DecimalEncoder(json.JSONEncoder):
    """Helper class to convert DynamoDB Decimal types to JSON"""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return int(obj) if obj % 1 == 0 else float(obj)
        return super(DecimalEncoder, self).default(obj)


def validate_order_request(body):
    """
    Validate order request payload
    
    Args:
        body (dict): Request body
        
    Returns:
        tuple: (is_valid, error_message)
    """
    required_fields = ['userId', 'items', 'shippingAddress']
    
    # Check required fields
    for field in required_fields:
        if field not in body:
            return False, f"Missing required field: {field}"
    
    # Validate items array
    if not isinstance(body['items'], list) or len(body['items']) == 0:
        return False, "Items must be a non-empty array"
    
    # Validate each item
    for idx, item in enumerate(body['items']):
        required_item_fields = ['productId', 'productName', 'quantity', 'price']
        for field in required_item_fields:
            if field not in item:
                return False, f"Item {idx}: Missing required field '{field}'"
        
        # Validate item values
        if not isinstance(item['quantity'], (int, float)) or item['quantity'] <= 0:
            return False, f"Item {idx}: Quantity must be a positive number"
        
        if not isinstance(item['price'], (int, float)) or item['price'] < 0:
            return False, f"Item {idx}: Price must be a non-negative number"
    
    # Validate shipping address
    shipping_required = ['street', 'city', 'state', 'zipCode', 'country']
    for field in shipping_required:
        if field not in body['shippingAddress']:
            return False, f"Shipping address missing required field: {field}"
    
    # Validate userId
    if not body['userId'] or len(body['userId']) > 100:
        return False, "userId must be between 1 and 100 characters"
    
    return True, None


def calculate_order_total(items):
    """Calculate total order amount"""
    total = Decimal('0')
    for item in items:
        total += Decimal(str(item['quantity'])) * Decimal(str(item['price']))
    return total


def create_order_item(body):
    """
    Create order item for DynamoDB
    
    Args:
        body (dict): Validated request body
        
    Returns:
        dict: Order item for DynamoDB
    """
    current_time = datetime.utcnow().isoformat() + 'Z'
    order_id = f"ORD-{uuid.uuid4().hex[:12]}"
    
    # Calculate total amount
    total_amount = calculate_order_total(body['items'])
    
    # Convert items to proper format
    items_for_db = []
    for item in body['items']:
        items_for_db.append({
            'productId': item['productId'],
            'productName': item['productName'],
            'quantity': Decimal(str(item['quantity'])),
            'price': Decimal(str(item['price'])),
            'subtotal': Decimal(str(item['quantity'])) * Decimal(str(item['price']))
        })
    
    order_item = {
        'PK': f"ORDER#{order_id}",
        'SK': f"ORDER#{order_id}",
        'orderId': order_id,
        'userId': body['userId'],
        'status': 'pending',
        'items': items_for_db,
        'totalAmount': total_amount,
        'shippingAddress': body['shippingAddress'],
        'createdAt': current_time,
        'updatedAt': current_time,
        'GSI1PK': f"USER#{body['userId']}",
        'GSI1SK': f"ORDER#{current_time}",
    }
    
    # Add optional fields
    if 'email' in body:
        order_item['email'] = body['email']
    
    if 'phone' in body:
        order_item['phone'] = body['phone']
    
    if 'notes' in body:
        order_item['notes'] = body['notes']
    
    return order_item


def publish_order_event(order_item):
    """
    Publish order created event to EventBridge
    
    Args:
        order_item (dict): Order data
        
    Returns:
        bool: Success status
    """
    try:
        # Prepare event detail
        event_detail = {
            'orderId': order_item['orderId'],
            'userId': order_item['userId'],
            'status': order_item['status'],
            'totalAmount': float(order_item['totalAmount']),
            'items': [
                {
                    'productId': item['productId'],
                    'quantity': int(item['quantity'])
                }
                for item in order_item['items']
            ],
            'email': order_item.get('email', ''),
            'timestamp': order_item['createdAt']
        }
        
        # Publish to EventBridge
        response = eventbridge.put_events(
            Entries=[
                {
                    'Source': 'order.service',
                    'DetailType': 'OrderCreated',
                    'Detail': json.dumps(event_detail),
                    'EventBusName': EVENT_BUS_NAME
                }
            ]
        )
        
        if response['FailedEntryCount'] > 0:
            print(f"Failed to publish event: {response['Entries']}")
            return False
        
        print(f"Successfully published OrderCreated event for order: {order_item['orderId']}")
        return True
        
    except Exception as e:
        print(f"Error publishing event: {str(e)}")
        return False


def lambda_handler(event, context):
    """
    Main Lambda handler function
    
    Args:
        event (dict): API Gateway event
        context (object): Lambda context
        
    Returns:
        dict: API Gateway response
    """
    print(f"Received event: {json.dumps(event)}")
    
    try:
        # Parse request body
        try:
            body = json.loads(event.get('body', '{}'))
        except json.JSONDecodeError:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'error': 'Invalid JSON in request body'
                })
            }
        
        # Validate request
        is_valid, error_message = validate_order_request(body)
        if not is_valid:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'error': 'Validation failed',
                    'message': error_message
                })
            }
        
        # Create order item
        order_item = create_order_item(body)
        
        # Save to DynamoDB
        orders_table.put_item(Item=order_item)
        print(f"Successfully created order: {order_item['orderId']}")
        
        # Publish event to EventBridge
        event_published = publish_order_event(order_item)
        if not event_published:
            print(f"Warning: Event not published for order {order_item['orderId']}")
        
        # Return success response
        return {
            'statusCode': 201,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'message': 'Order created successfully',
                'order': order_item
            }, cls=DecimalEncoder)
        }
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        error_message = e.response['Error']['Message']
        print(f"DynamoDB error [{error_code}]: {error_message}")
        
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'error': 'Failed to create order',
                'details': error_message
            })
        }
    
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'error': 'Internal server error'
            })
        }