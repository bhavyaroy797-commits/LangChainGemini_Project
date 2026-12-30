from dotenv import load_dotenv
from neo4j import GraphDatabase
import os

# Load credentials
load_dotenv()

URI = os.getenv("NEO4J_URI")
USERNAME = os.getenv("NEO4J_USERNAME")
PASSWORD = os.getenv("NEO4J_PASSWORD")

# Connect to Neo4j
driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)

try:
    driver.verify_connectivity()
    print("Connected to Neo4j successfully!")

    with driver.session() as session:
        result = session.run("RETURN 'Hello Neo4j!' AS message")

        for record in result:
            print(record["message"])

except Exception as e:
    print("Connection failed:", e)

finally:
    driver.close()