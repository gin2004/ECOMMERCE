import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
user = os.getenv("NEO4J_USER", "neo4j")
password = os.getenv("NEO4J_PASSWORD", "password123")

print(f"Connecting to Neo4j...")
print(f"URI: {uri}")
print(f"User: {user}")
print(f"Password: {password}")

try:
    driver = GraphDatabase.driver(uri, auth=(user, password))
    driver.verify_connectivity()
    print("✅ Neo4j connection successful!")
    
    with driver.session() as session:
        result = session.run("RETURN 'Hello from Python!' AS message")
        message = result.single()['message']
        print(f"✅ Query result: {message}")
    
    driver.close()
except Exception as e:
    print(f"❌ Neo4j connection failed: {e}")
