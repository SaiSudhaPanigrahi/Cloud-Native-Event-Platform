"""
Seed Inventory Script
Populates the DynamoDB inventory table with sample products
"""
import boto3
import sys
from decimal import Decimal
from datetime import datetime

# Initialize DynamoDB
dynamodb = boto3.resource('dynamodb')

# Sample products
SAMPLE_PRODUCTS = [
    {
        'productId': 'PROD001',
        'productName': 'AWS T-Shirt',
        'category': 'Apparel',
        'price': Decimal('25.00'),
        'stock': Decimal('100'),
        'reserved': Decimal('0'),
        'description': 'Official AWS branded t-shirt'
    },
    {
        'productId': 'PROD002',
        'productName': 'Terraform Mug',
        'category': 'Accessories',
        'price': Decimal('15.00'),
        'stock': Decimal('50'),
        'reserved': Decimal('0'),
        'description': 'Terraform logo coffee mug'
    },
    {
        'productId': 'PROD003',
        'productName': 'Lambda Function Hoodie',
        'category': 'Apparel',
        'price': Decimal('45.00'),
        'stock': Decimal('75'),
        'reserved': Decimal('0'),
        'description': 'Serverless computing hoodie'
    },
    {
        'productId': 'PROD004',
        'productName': 'DynamoDB Water Bottle',
        'category': 'Accessories',
        'price': Decimal('20.00'),
        'stock': Decimal('150'),
        'reserved': Decimal('0'),
        'description': 'Insulated water bottle with DynamoDB logo'
    },
    {
        'productId': 'PROD005',
        'productName': 'CloudWatch Notebook',
        'category': 'Office',
        'price': Decimal('10.00'),
        'stock': Decimal('200'),
        'reserved': Decimal('0'),
        'description': 'A5 notebook for monitoring your thoughts'
    },
    {
        'productId': 'PROD006',
        'productName': 'API Gateway Cap',
        'category': 'Accessories',
        'price': Decimal('18.00'),
        'stock': Decimal('80'),
        'reserved': Decimal('0'),
        'description': 'Baseball cap with API Gateway logo'
    },
    {
        'productId': 'PROD007',
        'productName': 'S3 Bucket Backpack',
        'category': 'Accessories',
        'price': Decimal('55.00'),
        'stock': Decimal('40'),
        'reserved': Decimal('0'),
        'description': 'Durable backpack for all your cloud storage needs'
    },
    {
        'productId': 'PROD008',
        'productName': 'EventBridge Poster',
        'category': 'Decor',
        'price': Decimal('12.00'),
        'stock': Decimal('100'),
        'reserved': Decimal('0'),
        'description': 'Event-driven architecture poster'
    },
    {
        'productId': 'PROD009',
        'productName': 'IAM Policy Sticker Pack',
        'category': 'Office',
        'price': Decimal('5.00'),
        'stock': Decimal('500'),
        'reserved': Decimal('0'),
        'description': 'Pack of 10 AWS IAM themed stickers'
    },
    {
        'productId': 'PROD010',
        'productName': 'VPC Network Diagram Puzzle',
        'category': 'Games',
        'price': Decimal('30.00'),
        'stock': Decimal('60'),
        'reserved': Decimal('0'),
        'description': '500-piece jigsaw puzzle of AWS VPC architecture'
    }
]


def get_table_name():
    """
    Get inventory table name from Terraform outputs or environment
    """
    try:
        # Try to get from Terraform outputs
        import subprocess
        import json
        
        result = subprocess.run(
            ['terraform', 'output', '-json'],
            cwd='infrastructure/terraform',
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            outputs = json.loads(result.stdout)
            table_name = outputs.get('inventory_table_name', {}).get('value')
            if table_name:
                return table_name
    except Exception as e:
        print(f"Could not get table name from Terraform: {e}")
    
    # Fallback: ask user
    table_name = input("Enter inventory table name (e.g., order-system-inventory-dev): ").strip()
    return table_name


def seed_inventory(table_name):
    """
    Seed the inventory table with sample products
    
    Args:
        table_name (str): DynamoDB table name
    """
    try:
        table = dynamodb.Table(table_name)
        current_time = datetime.utcnow().isoformat() + 'Z'
        
        print(f"\n{'='*60}")
        print(f"Seeding Inventory Table: {table_name}")
        print(f"{'='*60}\n")
        
        success_count = 0
        
        for product in SAMPLE_PRODUCTS:
            product_id = product['productId']
            
            # Create item with DynamoDB keys
            item = {
                'PK': f"PRODUCT#{product_id}",
                'SK': f"PRODUCT#{product_id}",
                **product,
                'createdAt': current_time,
                'updatedAt': current_time
            }
            
            try:
                table.put_item(Item=item)
                print(f"✓ Added: {product['productName']:<30} | Stock: {product['stock']:<5} | Price: ₹{product['price']}")
                success_count += 1
                
            except Exception as e:
                print(f"✗ Failed to add {product['productName']}: {str(e)}")
        
        print(f"\n{'='*60}")
        print(f"Seeding Complete: {success_count}/{len(SAMPLE_PRODUCTS)} products added")
        print(f"{'='*60}\n")
        
        # Display summary
        print("Inventory Summary by Category:")
        print("-" * 60)
        
        categories = {}
        for product in SAMPLE_PRODUCTS:
            category = product['category']
            if category not in categories:
                categories[category] = {'count': 0, 'total_stock': 0, 'total_value': 0}
            
            categories[category]['count'] += 1
            categories[category]['total_stock'] += int(product['stock'])
            categories[category]['total_value'] += float(product['stock']) * float(product['price'])
        
        for category, stats in sorted(categories.items()):
            print(f"{category:<15} | Products: {stats['count']:<3} | Stock: {stats['total_stock']:<5} | Value: ₹{stats['total_value']:,.2f}")
        
        total_stock = sum(int(p['stock']) for p in SAMPLE_PRODUCTS)
        total_value = sum(float(p['stock']) * float(p['price']) for p in SAMPLE_PRODUCTS)
        
        print("-" * 60)
        print(f"{'TOTAL':<15} | Products: {len(SAMPLE_PRODUCTS):<3} | Stock: {total_stock:<5} | Value: ₹{total_value:,.2f}")
        print("-" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n✗ Error seeding inventory: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def verify_table_exists(table_name):
    """
    Verify that the table exists
    
    Args:
        table_name (str): Table name to verify
        
    Returns:
        bool: True if table exists
    """
    try:
        table = dynamodb.Table(table_name)
        table.load()
        return True
    except Exception as e:
        print(f"✗ Table '{table_name}' not found or not accessible")
        print(f"  Error: {str(e)}")
        return False


def main():
    """Main function"""
    print("\n" + "="*60)
    print(" AWS EVENT-DRIVEN ORDER SYSTEM - INVENTORY SEEDER")
    print("="*60 + "\n")
    
    # Get table name
    if len(sys.argv) > 1:
        table_name = sys.argv[1]
    else:
        table_name = get_table_name()
    
    if not table_name:
        print("✗ No table name provided. Exiting.")
        sys.exit(1)
    
    print(f"Target Table: {table_name}\n")
    
    # Verify table exists
    if not verify_table_exists(table_name):
        print("\nMake sure:")
        print("  1. You've deployed the infrastructure with Terraform")
        print("  2. AWS credentials are configured (aws configure)")
        print("  3. You have permissions to access DynamoDB")
        sys.exit(1)
    
    # Confirm action
    response = input(f"\nThis will add {len(SAMPLE_PRODUCTS)} products to '{table_name}'. Continue? (yes/no): ").strip().lower()
    
    if response not in ['yes', 'y']:
        print("Operation cancelled.")
        sys.exit(0)
    
    # Seed inventory
    success = seed_inventory(table_name)
    
    if success:
        print("\n✓ Inventory seeding completed successfully!")
        print("\nYou can now create orders that reference these product IDs:")
        print("  " + ", ".join([p['productId'] for p in SAMPLE_PRODUCTS[:5]]) + ", ...")
    else:
        print("\n✗ Inventory seeding failed")
        sys.exit(1)


if __name__ == '__main__':
    main()