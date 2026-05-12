"""
Clear all data from Neo4j.
"""

import os

# Load .env TRƯỚC KHI setup Django
from dotenv import load_dotenv
load_dotenv()

import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from recommendations import graph

def clear_neo4j():
    """Delete all nodes and relationships."""
    
    print("🗑️  Clearing Neo4j database...")
    
    # Delete all relationships and nodes
    result = graph.run_query("""
        MATCH (n)
        DETACH DELETE n
    """)
    
    print("✅ Neo4j database cleared")
    
    # Verify
    count = graph.run_query("MATCH (n) RETURN count(n) AS count")
    if count:
        print(f"📊 Remaining nodes: {count[0]['count']}")

if __name__ == "__main__":
    confirm = input("⚠️  This will delete ALL data in Neo4j. Continue? (yes/no): ")
    if confirm.lower() == 'yes':
        clear_neo4j()
    else:
        print("❌ Cancelled")
