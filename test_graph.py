from pathlib import Path
from dotenv import load_dotenv
import os

from langchain_community.document_loaders import PyPDFLoader
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_neo4j import Neo4jGraph, LLMGraphTransformer

# Load environment variables
load_dotenv(Path(__file__).resolve().parent / ".env")

# Step 1: Load PDF
loader = PyPDFLoader("AI_Knowledge_Graph_Sample.pdf")
documents = loader.load()

print("PDF loaded successfully!")
print("Total pages:", len(documents))

# Step 2: Initialize Gemini
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    temperature=0
)

# Step 3: Extract nodes and relationships
transformer = LLMGraphTransformer(llm=llm)

graph_documents = transformer.convert_to_graph_documents(documents)

print("Graph information extracted!")
print("Nodes:", graph_documents[0].nodes)
print("Relationships:", graph_documents[0].relationships)

# Step 4: Connect to Neo4j
graph = Neo4jGraph(
    url=os.getenv("NEO4J_URI"),
    username=os.getenv("NEO4J_USERNAME"),
    password=os.getenv("NEO4J_PASSWORD"),
    database="eec36516"
)

# Step 5: Save graph in Neo4j
graph.add_graph_documents(
    graph_documents,
    include_source=True
)

print("PDF Knowledge Graph saved successfully!")