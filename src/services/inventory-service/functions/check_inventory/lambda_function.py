"""
Inventory Service - Check and Update Inventory Lambda Function
Triggered by SQS queue when OrderCreated event occurs
"""
import json
import os
from datetime import datetime
from decimal import Decimal
import boto3
from botocore.exceptions import ClientError

# Initialize AWS clients
dynamodb = boto3.resource('dynamodb')
sqs = boto3.client('sqs')

# Environment variables
INVENTORY_TABLE_NAME = os.environ.get('INVENTORY_TABLE_NAME')
ORDERS_TABLE_NAME = os.environ.get('ORDERS_TABLE_NAME')
DLQ_URL = os.environ.get('DLQ_URL', '')

inventory_table = dynamodb.Table(INVENTORY_TABLE_NAME)
orders_table = dynamodb.Table(ORDERS_TABLE_NAME)


def get_product_inventory(product_id):
    """
    Get current inventory for a product
    
    Args:
        product_id (str): Product ID
        
    Returns:
        dict: Inventory item or None
    """
    try:
        response = inventory_table.get_item(
            Key={
                'PK': f"PRODUCT#{product_id}",
                'SK': f"PRODUCT#{product_id}"
            }
        )
        return response.get('Item')
    except ClientError as e:
        print(f"Error fetching inventory for {product_id}: {str(e)}")
        return None


def update_inventory(product_id, quantity_ordered, current_stock):
    """
    Update inventory after order is placed
    
    Args:
        product_id (str): Product ID
        quantity_ordered (int): Quantity ordered
        current_stock (int): Current stock level
        
    Returns:
        bool: Success status
    """
    try:
        new_stock = current_stock - quantity_ordered
        current_time = datetime.utcnow().isoformat() + 'Z'
        
        # Update inventory with optimistic locking
        response = inventory_table.update_item(
            Key={
                'PK': f"PRODUCT#{product_id}",
                'SK': f"PRODUCT#{product_id}"
            },
            UpdateExpression='SET stock = :new_stock, reserved = reserved + :qty, updatedAt = :timestamp',
            ExpressionAttributeValues={
                ':new_stock': Decimal(str(new_stock)),
                ':qty': Decimal(str(quantity_ordered)),
                ':timestamp': current_time,
                ':expected_stock': Decimal(str(current_stock))
            },
            ConditionExpression='stock = :expected_stock',
            ReturnValues='UPDATED_NEW'
        )
        
        print(f"Successfully updated inventory for {product_id}: {current_stock} -> {new_stock}")
        return True
        
    except ClientError as e:
        if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
            print(f"Concurrent update detected for {product_id}. Inventory may have changed.")
        else:
            print(f"Error updating inventory for {product_id}: {str(e)}")
        return False


def update_order_status(order_id, status, inventory_status):
    """
    Update order status based on inventory check
    
    Args:
        order_id (str): Order ID
        status (str): New order status
        inventory_status (dict): Inventory check results
        
    Returns:
        bool: Success status
    """
    try:
        current_time = datetime.utcnow().isoformat() + 'Z'
        
        orders_table.update_item(
            Key={
                'PK': f"ORDER#{order_id}",
                'SK': f"ORDER#{order_id}"
            },
            UpdateExpression='SET #status = :status, inventoryStatus = :inv_status, updatedAt = :timestamp',
            ExpressionAttributeNames={
                '#status': 'status'
            },
            ExpressionAttributeValues={
                ':status': status,
                ':inv_status': inventory_status,
                ':timestamp': current_time
            }
        )
        print(f"Updated order {order_id} status to: {status}")
        return True
        
    except ClientError as e:
        print(f"Error updating order status: {str(e)}")
        return False


def process_order_event(event_detail):
    """
    Process order created event and check inventory
    
    Args:
        event_detail (dict): Event detail from SQS message
        
    Returns:
        dict: Processing result
    """
    order_id = event_detail.get('orderId')
    items = event_detail.get('items', [])
    
    print(f"Processing inventory check for order: {order_id}")
    print(f"Items to check: {json.dumps(items)}")
    
    inventory_results = []
    all_available = True
    
    # Check inventory for each item
    for item in items:
        product_id = item.get('productId')
        quantity_ordered = int(item.get('quantity', 0))
        
        # Get current inventory
        inventory = get_product_inventory(product_id)
        
        if not inventory:
            print(f"Product {product_id} not found in inventory")
            inventory_results.append({
                'productId': product_id,
                'available': False,
                'reason': 'Product not found'
            })
            all_available = False
            continue
        
        current_stock = int(inventory.get('stock', 0))
        product_name = inventory.get('productName', 'Unknown')
        
        print(f"Product: {product_name}, Requested: {quantity_ordered}, Available: {current_stock}")
        
        # Check if sufficient stock
        if current_stock >= quantity_ordered:
            # Update inventory
            success = update_inventory(product_id, quantity_ordered, current_stock)
            
            inventory_results.append({
                'productId': product_id,
                'productName': product_name,
                'available': True,
                'requestedQuantity': quantity_ordered,
                'availableStock': current_stock,
                'updated': success
            })
            
            if not success:
                all_available = False
        else:
            print(f"Insufficient stock for {product_id}: needed {quantity_ordered}, available {current_stock}")
            inventory_results.append({
                'productId': product_id,
                'productName': product_name,
                'available': False,
                'requestedQuantity': quantity_ordered,
                'availableStock': current_stock,
                'reason': 'Insufficient stock'
            })
            all_available = False
    
    # Update order status based on inventory check
    if all_available:
        update_order_status(order_id, 'confirmed', {
            'status': 'available',
            'items': inventory_results
        })
    else:
        update_order_status(order_id, 'pending_inventory', {
            'status': 'partially_available',
            'items': inventory_results
        })
    
    return {
        'orderId': order_id,
        'allAvailable': all_available,
        'inventoryResults': inventory_results
    }


def lambda_handler(event, context):
    """
    Main Lambda handler for SQS-triggered inventory checks
    
    Args:
        event (dict): SQS event
        context (object): Lambda context
        
    Returns:
        dict: Batch processing result
    """
    print(f"Received SQS event: {json.dumps(event)}")
    
    results = {
        'batchItemFailures': []
    }
    
    # Process each message in the batch
    for record in event.get('Records', []):
        message_id = record.get('messageId')
        receipt_handle = record.get('receiptHandle')
        
        try:
            # Parse SQS message body
            message_body = json.loads(record.get('body', '{}'))
            
            # EventBridge events are wrapped
            if 'detail' in message_body:
                event_detail = message_body['detail']
            else:
                event_detail = message_body
            
            # Process the order event
            result = process_order_event(event_detail)
            
            print(f"Successfully processed message {message_id}")
            print(f"Result: {json.dumps(result)}")
            
        except json.JSONDecodeError as e:
            print(f"Invalid JSON in message {message_id}: {str(e)}")
            # Add to failed items to retry
            results['batchItemFailures'].append({
                'itemIdentifier': message_id
            })
            
        except Exception as e:
            print(f"Error processing message {message_id}: {str(e)}")
            import traceback
            traceback.print_exc()
            
            # Add to failed items to retry
            results['batchItemFailures'].append({
                'itemIdentifier': message_id
            })
    
    return results