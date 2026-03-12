"""
Order Service - Get Orders Lambda Function
Handles GET /orders and GET /orders/{orderId} endpoints
"""
import json
import os
from decimal import Decimal
import boto3
from botocore.exceptions import ClientError

# Initialize DynamoDB client
dynamodb = boto3.resource('dynamodb')

# Environment variables
ORDERS_TABLE_NAME = os.environ.get('ORDERS_TABLE_NAME')
orders_table = dynamodb.Table(ORDERS_TABLE_NAME)


class DecimalEncoder(json.JSONEncoder):
    """Helper class to convert DynamoDB Decimal types to JSON"""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return int(obj) if obj % 1 == 0 else float(obj)
        return super(DecimalEncoder, self).default(obj)


def get_order_by_id(order_id):
    """
    Retrieve a specific order by ID
    
    Args:
        order_id (str): Order ID
        
    Returns:
        tuple: (order_item, error_message)
    """
    try:
        response = orders_table.get_item(
            Key={
                'PK': f"ORDER#{order_id}",
                'SK': f"ORDER#{order_id}"
            }
        )
        
        if 'Item' not in response:
            return None, f"Order not found: {order_id}"
        
        return response['Item'], None
        
    except ClientError as e:
        error_message = e.response['Error']['Message']
        print(f"DynamoDB error: {error_message}")
        return None, f"Database error: {error_message}"


def get_all_orders(limit=20, last_evaluated_key=None):
    """
    Retrieve all orders with pagination
    
    Args:
        limit (int): Maximum number of orders to return
        last_evaluated_key (dict): Pagination token
        
    Returns:
        tuple: (orders_list, last_key, error_message)
    """
    try:
        scan_kwargs = {
            'Limit': limit,
            'FilterExpression': 'begins_with(PK, :pk_prefix)',
            'ExpressionAttributeValues': {
                ':pk_prefix': 'ORDER#'
            }
        }
        
        if last_evaluated_key:
            scan_kwargs['ExclusiveStartKey'] = last_evaluated_key
        
        response = orders_table.scan(**scan_kwargs)
        
        orders = response.get('Items', [])
        next_key = response.get('LastEvaluatedKey')
        
        return orders, next_key, None
        
    except ClientError as e:
        error_message = e.response['Error']['Message']
        print(f"DynamoDB error: {error_message}")
        return None, None, f"Database error: {error_message}"


def get_orders_by_user(user_id, limit=20):
    """
    Retrieve orders for a specific user using GSI
    
    Args:
        user_id (str): User ID
        limit (int): Maximum number of orders to return
        
    Returns:
        tuple: (orders_list, error_message)
    """
    try:
        response = orders_table.query(
            IndexName='GSI1',
            KeyConditionExpression='GSI1PK = :user_pk',
            ExpressionAttributeValues={
                ':user_pk': f"USER#{user_id}"
            },
            Limit=limit,
            ScanIndexForward=False  # Most recent first
        )
        
        orders = response.get('Items', [])
        return orders, None
        
    except ClientError as e:
        error_message = e.response['Error']['Message']
        print(f"DynamoDB error: {error_message}")
        return None, f"Database error: {error_message}"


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
        http_method = event.get('httpMethod')
        path_parameters = event.get('pathParameters') or {}
        query_parameters = event.get('queryStringParameters') or {}
        
        # Handle GET /orders/{orderId}
        if 'orderId' in path_parameters:
            order_id = path_parameters['orderId']
            print(f"Fetching order: {order_id}")
            
            order, error = get_order_by_id(order_id)
            
            if error:
                return {
                    'statusCode': 404,
                    'headers': {
                        'Content-Type': 'application/json',
                        'Access-Control-Allow-Origin': '*'
                    },
                    'body': json.dumps({
                        'error': error
                    })
                }
            
            return {
                'statusCode': 200,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'order': order
                }, cls=DecimalEncoder)
            }
        
        # Handle GET /orders/user/{userId}
        if 'userId' in path_parameters:
            user_id = path_parameters['userId']
            limit = int(query_parameters.get('limit', 20))
            print(f"Fetching orders for user: {user_id}")
            
            orders, error = get_orders_by_user(user_id, limit)
            
            if error:
                return {
                    'statusCode': 500,
                    'headers': {
                        'Content-Type': 'application/json',
                        'Access-Control-Allow-Origin': '*'
                    },
                    'body': json.dumps({
                        'error': error
                    })
                }
            
            return {
                'statusCode': 200,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'orders': orders,
                    'count': len(orders)
                }, cls=DecimalEncoder)
            }
        
        # Handle GET /orders (list all)
        limit = int(query_parameters.get('limit', 20))
        last_key = query_parameters.get('lastKey')
        
        # Parse lastKey if provided (base64 encoded in production)
        last_evaluated_key = None
        if last_key:
            try:
                import base64
                last_evaluated_key = json.loads(base64.b64decode(last_key))
            except Exception as e:
                print(f"Invalid lastKey: {str(e)}")
        
        print(f"Fetching all orders (limit: {limit})")
        
        orders, next_key, error = get_all_orders(limit, last_evaluated_key)
        
        if error:
            return {
                'statusCode': 500,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'error': error
                })
            }
        
        response_body = {
            'orders': orders,
            'count': len(orders)
        }
        
        # Include pagination token if there are more results
        if next_key:
            import base64
            encoded_key = base64.b64encode(
                json.dumps(next_key, cls=DecimalEncoder).encode()
            ).decode()
            response_body['lastEvaluatedKey'] = encoded_key
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(response_body, cls=DecimalEncoder)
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