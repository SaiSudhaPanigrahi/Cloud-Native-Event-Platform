"""
Notification Service - Send Order Confirmation Lambda Function
Triggered by SNS topic when OrderCreated event occurs
"""
import json
import os
from datetime import datetime
import boto3
from botocore.exceptions import ClientError

# Initialize AWS clients
ses = boto3.client('ses')
dynamodb = boto3.resource('dynamodb')

# Environment variables
SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'noreply@example.com')
ORDERS_TABLE_NAME = os.environ.get('ORDERS_TABLE_NAME')
ENVIRONMENT = os.environ.get('ENVIRONMENT', 'dev')

orders_table = dynamodb.Table(ORDERS_TABLE_NAME)


def get_order_details(order_id):
    """
    Fetch complete order details from DynamoDB
    
    Args:
        order_id (str): Order ID
        
    Returns:
        dict: Order details or None
    """
    try:
        response = orders_table.get_item(
            Key={
                'PK': f"ORDER#{order_id}",
                'SK': f"ORDER#{order_id}"
            }
        )
        return response.get('Item')
    except ClientError as e:
        print(f"Error fetching order {order_id}: {str(e)}")
        return None


def format_currency(amount):
    """Format amount as currency"""
    return f"₹{float(amount):,.2f}"


def generate_email_html(order):
    """
    Generate HTML email content
    
    Args:
        order (dict): Order details
        
    Returns:
        str: HTML email content
    """
    order_id = order.get('orderId', 'Unknown')
    user_id = order.get('userId', 'Unknown')
    status = order.get('status', 'pending').upper()
    total_amount = order.get('totalAmount', 0)
    created_at = order.get('createdAt', datetime.utcnow().isoformat())
    items = order.get('items', [])
    shipping_address = order.get('shippingAddress', {})
    
    # Generate items HTML
    items_html = ""
    for item in items:
        product_name = item.get('productName', 'Unknown Product')
        quantity = item.get('quantity', 0)
        price = item.get('price', 0)
        subtotal = item.get('subtotal', quantity * price)
        
        items_html += f"""
        <tr>
            <td style="padding: 10px; border-bottom: 1px solid #ddd;">{product_name}</td>
            <td style="padding: 10px; border-bottom: 1px solid #ddd; text-align: center;">{int(quantity)}</td>
            <td style="padding: 10px; border-bottom: 1px solid #ddd; text-align: right;">{format_currency(price)}</td>
            <td style="padding: 10px; border-bottom: 1px solid #ddd; text-align: right;"><strong>{format_currency(subtotal)}</strong></td>
        </tr>
        """
    
    # Format shipping address
    address_html = f"""
    {shipping_address.get('street', '')}<br>
    {shipping_address.get('city', '')}, {shipping_address.get('state', '')} {shipping_address.get('zipCode', '')}<br>
    {shipping_address.get('country', '')}
    """
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
            <h1 style="color: white; margin: 0; font-size: 28px;">Order Confirmation</h1>
            <p style="color: #f0f0f0; margin: 10px 0 0 0;">Thank you for your order!</p>
        </div>
        
        <div style="background: #f9f9f9; padding: 30px; border-left: 1px solid #ddd; border-right: 1px solid #ddd;">
            <div style="background: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                <h2 style="color: #667eea; margin-top: 0; border-bottom: 2px solid #667eea; padding-bottom: 10px;">Order Details</h2>
                <table style="width: 100%; border-collapse: collapse; margin-top: 15px;">
                    <tr>
                        <td style="padding: 8px 0; font-weight: bold;">Order ID:</td>
                        <td style="padding: 8px 0; text-align: right;">{order_id}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px 0; font-weight: bold;">Status:</td>
                        <td style="padding: 8px 0; text-align: right;"><span style="background: #4CAF50; color: white; padding: 4px 12px; border-radius: 12px; font-size: 12px;">{status}</span></td>
                    </tr>
                    <tr>
                        <td style="padding: 8px 0; font-weight: bold;">Order Date:</td>
                        <td style="padding: 8px 0; text-align: right;">{created_at[:10]}</td>
                    </tr>
                </table>
            </div>
            
            <div style="background: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                <h2 style="color: #667eea; margin-top: 0; border-bottom: 2px solid #667eea; padding-bottom: 10px;">Items Ordered</h2>
                <table style="width: 100%; border-collapse: collapse; margin-top: 15px;">
                    <thead>
                        <tr style="background: #f5f5f5;">
                            <th style="padding: 10px; text-align: left; border-bottom: 2px solid #667eea;">Product</th>
                            <th style="padding: 10px; text-align: center; border-bottom: 2px solid #667eea;">Qty</th>
                            <th style="padding: 10px; text-align: right; border-bottom: 2px solid #667eea;">Price</th>
                            <th style="padding: 10px; text-align: right; border-bottom: 2px solid #667eea;">Subtotal</th>
                        </tr>
                    </thead>
                    <tbody>
                        {items_html}
                    </tbody>
                    <tfoot>
                        <tr>
                            <td colspan="3" style="padding: 15px 10px; text-align: right; font-weight: bold; font-size: 18px; border-top: 2px solid #667eea;">Total:</td>
                            <td style="padding: 15px 10px; text-align: right; font-weight: bold; font-size: 18px; color: #667eea; border-top: 2px solid #667eea;">{format_currency(total_amount)}</td>
                        </tr>
                    </tfoot>
                </table>
            </div>
            
            <div style="background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                <h2 style="color: #667eea; margin-top: 0; border-bottom: 2px solid #667eea; padding-bottom: 10px;">Shipping Address</h2>
                <p style="margin: 15px 0; line-height: 1.8;">
                    {address_html}
                </p>
            </div>
        </div>
        
        <div style="background: #333; color: white; padding: 20px; text-align: center; border-radius: 0 0 10px 10px;">
            <p style="margin: 0 0 10px 0; font-size: 14px;">Questions? Contact us at support@example.com</p>
            <p style="margin: 0; font-size: 12px; color: #999;">This is an automated email from Event-Driven Order System [{ENVIRONMENT}]</p>
        </div>
    </body>
    </html>
    """
    return html


def generate_email_text(order):
    """
    Generate plain text email content
    
    Args:
        order (dict): Order details
        
    Returns:
        str: Plain text email content
    """
    order_id = order.get('orderId', 'Unknown')
    status = order.get('status', 'pending').upper()
    total_amount = order.get('totalAmount', 0)
    items = order.get('items', [])
    shipping_address = order.get('shippingAddress', {})
    
    items_text = "\n".join([
        f"  - {item.get('productName')} x {int(item.get('quantity', 0))} = {format_currency(item.get('subtotal', 0))}"
        for item in items
    ])
    
    text = f"""
ORDER CONFIRMATION
==================

Thank you for your order!

Order ID: {order_id}
Status: {status}

ITEMS:
{items_text}

TOTAL: {format_currency(total_amount)}

SHIPPING ADDRESS:
{shipping_address.get('street', '')}
{shipping_address.get('city', '')}, {shipping_address.get('state', '')} {shipping_address.get('zipCode', '')}
{shipping_address.get('country', '')}

---
This is an automated email from Event-Driven Order System
    """
    return text


def send_email_notification(order):
    """
    Send order confirmation email via AWS SES
    
    Args:
        order (dict): Order details
        
    Returns:
        bool: Success status
    """
    recipient_email = order.get('email')
    
    if not recipient_email:
        print(f"No email address provided for order {order.get('orderId')}")
        return False
    
    order_id = order.get('orderId', 'Unknown')
    
    try:
        # Generate email content
        html_body = generate_email_html(order)
        text_body = generate_email_text(order)
        
        # Send email via SES
        response = ses.send_email(
            Source=SENDER_EMAIL,
            Destination={
                'ToAddresses': [recipient_email]
            },
            Message={
                'Subject': {
                    'Data': f'Order Confirmation - {order_id}',
                    'Charset': 'UTF-8'
                },
                'Body': {
                    'Text': {
                        'Data': text_body,
                        'Charset': 'UTF-8'
                    },
                    'Html': {
                        'Data': html_body,
                        'Charset': 'UTF-8'
                    }
                }
            }
        )
        
        message_id = response.get('MessageId')
        print(f"Successfully sent email to {recipient_email}. MessageId: {message_id}")
        return True
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        error_message = e.response['Error']['Message']
        
        if error_code == 'MessageRejected':
            print(f"Email rejected: {error_message}")
        elif error_code == 'MailFromDomainNotVerified':
            print(f"Sender email not verified in SES: {SENDER_EMAIL}")
            print("Note: In sandbox mode, both sender and recipient must be verified")
        else:
            print(f"SES error [{error_code}]: {error_message}")
        
        return False
    
    except Exception as e:
        print(f"Unexpected error sending email: {str(e)}")
        return False


def lambda_handler(event, context):
    """
    Main Lambda handler for SNS-triggered notifications
    
    Args:
        event (dict): SNS event
        context (object): Lambda context
        
    Returns:
        dict: Processing result
    """
    print(f"Received SNS event: {json.dumps(event)}")
    
    success_count = 0
    failure_count = 0
    
    # Process each SNS record
    for record in event.get('Records', []):
        try:
            # Parse SNS message
            message = json.loads(record['Sns']['Message'])
            
            # EventBridge events are wrapped in 'detail'
            if 'detail' in message:
                event_detail = message['detail']
            else:
                event_detail = message
            
            order_id = event_detail.get('orderId')
            
            if not order_id:
                print("No orderId in event detail")
                failure_count += 1
                continue
            
            print(f"Processing notification for order: {order_id}")
            
            # Get complete order details
            order = get_order_details(order_id)
            
            if not order:
                print(f"Order {order_id} not found in database")
                failure_count += 1
                continue
            
            # Send email notification
            if send_email_notification(order):
                success_count += 1
            else:
                failure_count += 1
                
        except json.JSONDecodeError as e:
            print(f"Invalid JSON in SNS message: {str(e)}")
            failure_count += 1
            
        except Exception as e:
            print(f"Error processing SNS record: {str(e)}")
            import traceback
            traceback.print_exc()
            failure_count += 1
    
    result = {
        'statusCode': 200 if failure_count == 0 else 207,
        'body': json.dumps({
            'message': 'Notification processing complete',
            'successCount': success_count,
            'failureCount': failure_count
        })
    }
    
    print(f"Processing complete: {success_count} succeeded, {failure_count} failed")
    return result