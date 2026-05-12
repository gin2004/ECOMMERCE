"""
Populate Neo4j with large dataset (5000+ behaviors).
"""

import os
import random
from datetime import datetime, timedelta

# Load .env TRƯỚC KHI setup Django
from dotenv import load_dotenv
load_dotenv()

import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from recommendations import graph

def populate_large_dataset(num_samples=5000):
    """Populate Neo4j with large behavior dataset."""
    
    print(f"🚀 Populating Neo4j with {num_samples} behaviors...")
    
    # Configuration
    num_users = 100
    num_products = 200
    
    # Create users
    print("Creating users...")
    users = []
    for i in range(1, num_users + 1):
        user_id = f"user_{i}"
        graph.upsert_user(user_id, f"User {i}")
        users.append(user_id)
    print(f"✅ Created {len(users)} users")
    
    # Create products with categories
    print("Creating products...")
    categories = [
        ("Electronics", "cat_1"),
        ("Books", "cat_2"),
        ("Clothing", "cat_3"),
        ("Home & Kitchen", "cat_4"),
        ("Sports", "cat_5"),
        ("Toys", "cat_6"),
        ("Beauty", "cat_7"),
        ("Automotive", "cat_8"),
    ]
    
    for cat_name, cat_id in categories:
        graph.upsert_category(cat_id, cat_name)
    
    products = []
    for i in range(1, num_products + 1):
        product_id = f"prod_{i}"
        cat_name, cat_id = random.choice(categories)
        price = random.randint(10, 1000)
        graph.upsert_product(product_id, f"Product {i}", cat_name, price)
        graph.link_product_category(product_id, cat_id)
        products.append(product_id)
    print(f"✅ Created {len(products)} products")
    
    # Create behaviors
    print("Creating behaviors...")
    actions = (
        ["VIEWED"] * 60 +
        ["ADDED_TO_CART"] * 25 +
        ["PURCHASED"] * 15
    )
    
    samples_per_user = num_samples // num_users
    behavior_count = 0
    
    for idx, user_id in enumerate(users, 1):
        # Each user has preferred products
        user_product_pool = random.sample(products, random.randint(20, 50))
        
        for _ in range(samples_per_user):
            product_id = random.choice(user_product_pool)
            action = random.choice(actions)
            
            if action == "VIEWED":
                duration = random.randint(5, 300)
                graph.record_view(user_id, product_id, duration)
            elif action == "ADDED_TO_CART":
                graph.record_cart_add(user_id, product_id)
            elif action == "PURCHASED":
                quantity = random.randint(1, 3)
                graph.record_purchase(user_id, product_id, quantity)
            
            behavior_count += 1
        
        if idx % 10 == 0:
            print(f"  Progress: {idx}/{num_users} users ({behavior_count} behaviors)")
    
    print(f"✅ Created {behavior_count} behaviors")
    
    # Verify
    result = graph.run_query("""
        MATCH (u:User)-[r:VIEWED|ADDED_TO_CART|PURCHASED]->(p:Product)
        RETURN count(r) AS total
    """)
    
    print(f"\n📊 Verification:")
    if result:
        print(f"  - Total behaviors in Neo4j: {result[0]['total']}")
    
    print(f"\n🎉 Large dataset created successfully!")

if __name__ == "__main__":
    import sys
    
    num_samples = 5000
    if len(sys.argv) > 1:
        num_samples = int(sys.argv[1])
    
    populate_large_dataset(num_samples)
