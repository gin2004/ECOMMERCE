"""
Create sample behavior data for training.
"""

import os
import random

# Load .env TRƯỚC KHI setup Django
from dotenv import load_dotenv
load_dotenv()

import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from recommendations import graph

def create_sample_data():
    """Create sample users, products, and behaviors."""
    
    print("🚀 Creating sample data...")
    
    # Create users
    users = []
    for i in range(1, 21):  # 20 users
        user_id = f"user_{i}"
        graph.upsert_user(user_id, f"User {i}")
        users.append(user_id)
    print(f"✅ Created {len(users)} users")
    
    # Create products
    categories = ["Electronics", "Books", "Clothing", "Home", "Sports"]
    products = []
    for i in range(1, 51):  # 50 products
        product_id = f"prod_{i}"
        category = random.choice(categories)
        price = random.randint(10, 1000)
        graph.upsert_product(product_id, f"Product {i}", category, price)
        products.append(product_id)
    print(f"✅ Created {len(products)} products")
    
    # Create categories
    for cat_id, cat_name in enumerate(categories, 1):
        graph.upsert_category(f"cat_{cat_id}", cat_name)
    
    # Link products to categories
    for i, product_id in enumerate(products, 1):
        cat_idx = (i % len(categories)) + 1
        graph.link_product_category(product_id, f"cat_{cat_idx}")
    print(f"✅ Linked products to categories")
    
    # Create behaviors
    actions = ["VIEWED", "VIEWED", "VIEWED", "ADDED_TO_CART", "PURCHASED"]
    behavior_count = 0
    
    for user_id in users:
        # Each user interacts with 10-30 products
        num_interactions = random.randint(10, 30)
        user_products = random.sample(products, num_interactions)
        
        for product_id in user_products:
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
    
    print(f"✅ Created {behavior_count} behavior events")
    
    # Verify
    result = graph.run_query("""
        MATCH (u:User)-[r]->(p:Product)
        RETURN count(r) AS total_relationships
    """)

    print(f"\n📊 Verification:")
    if result and len(result) > 0:
        print(f"  - Total relationships in Neo4j: {result[0]['total_relationships']}")
    else:
        print(f"  - Could not verify (Neo4j connection issue)")
        print(f"  - But {behavior_count} events were created")

    print(f"\n🎉 Sample data created successfully!")


if __name__ == "__main__":
    create_sample_data()
