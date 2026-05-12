"""
Export behavior data từ Neo4j để train deep learning models.
"""

import os
import sys
import time

# Load .env TRƯỚC KHI setup Django
from dotenv import load_dotenv
load_dotenv()

import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

# Now import Django modules
import json
import csv
from recommendations import graph

def export_behavior_data(max_retries=3):
    """Export all behavior data to CSV with retry logic."""
    
    for attempt in range(max_retries):
        print(f"Fetching behavior data from Neo4j (attempt {attempt + 1}/{max_retries})...")
        
        # Query tất cả behavior events
        # ✨ FIX: Convert timestamp to string và bỏ ORDER BY để tăng tốc
        behaviors = graph.run_query("""
            MATCH (u:User)-[r:VIEWED|ADDED_TO_CART|PURCHASED]->(p:Product)
            RETURN 
                u.id AS user_id,
                p.id AS product_id,
                p.name AS product_name,
                type(r) AS action,
                toString(r.timestamp) AS timestamp
        """)
        
        print(f"  → Query returned {len(behaviors)} records")
        
        if behaviors:
            break
        
        if attempt < max_retries - 1:
            print(f"⏳ No data yet, waiting 5 seconds before retry...")
            time.sleep(5)
    
    if not behaviors:
        print("❌ No behavior data found in Neo4j after retries!")
        print("💡 Tip: Run create_sample_data.py first")
        return
    
    # Save to CSV
    csv_file = 'behavior_data.csv'
    with open(csv_file, 'w', newline='', encoding='utf-8') as f:
        if behaviors:
            writer = csv.DictWriter(f, fieldnames=behaviors[0].keys())
            writer.writeheader()
            writer.writerows(behaviors)
    
    print(f"✅ Exported {len(behaviors)} behavior records to {csv_file}")
    
    # Statistics
    users = set(b['user_id'] for b in behaviors)
    products = set(b['product_id'] for b in behaviors)
    
    print(f"\n📊 Statistics:")
    print(f"  - Users: {len(users)}")
    print(f"  - Products: {len(products)}")
    print(f"  - Total events: {len(behaviors)}")
    
    # Action distribution
    from collections import Counter
    action_counts = Counter(b['action'] for b in behaviors)
    print(f"\n📈 Action distribution:")
    for action, count in action_counts.items():
        print(f"  - {action}: {count}")
    
    return csv_file

if __name__ == "__main__":
    export_behavior_data()
