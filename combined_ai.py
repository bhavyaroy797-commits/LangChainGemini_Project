from pathlib import Path
from dotenv import load_dotenv
import os

from langchain_google_genai import (
    ChatGoogleGenerativeAI,
    GoogleGenerativeAIEmbeddings
)
from langchain_chroma import Chroma
from langchain_neo4j import Neo4jGraph

# Load environment variables
load_dotenv(Path(__file__).resolve().parent / ".env")

# 1. Connect to Chroma
embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001"
)

vector_store = Chroma(
    persist_directory="./chroma_db",
    embedding_function=embeddings
)

# 2. Connect to Neo4j
graph = Neo4jGraph(
    url=os.getenv("NEO4J_URI"),
    username=os.getenv("NEO4J_USERNAME"),
    password=os.getenv("NEO4J_PASSWORD"),
    database="eec36516"
)

# 3. Initialize Gemini
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite"
)

# 4. Ask a question
question = "Explain the relationship between Machine Learning and Deep Learning."

# 5. Retrieve relevant PDF text from Chroma
documents = vector_store.similarity_search(question, k=3)

pdf_context = "\n\n".join(
    doc.page_content for doc in documents
)

# 6. Retrieve relationships from Neo4j
graph_results = graph.query("""
MATCH (a)-[r]->(b)
RETURN
    labels(a) AS source_type,
    properties(a) AS source,
    type(r) AS relationship,
    labels(b) AS target_type,
    properties(b) AS target
LIMIT 20
""")

graph_context = "\n".join(
    str(item) for item in graph_results
)

# 7. Combine both sources
context = f"""
PDF INFORMATION:
{pdf_context}

KNOWLEDGE GRAPH INFORMATION:
{graph_context}
"""

# 8. Ask Gemini
prompt = f"""
Answer the question using only the provided information.

If the answer is not available, say:
I do not know.

Context:
{context}

Question:
{question}

Answer:
"""

response = llm.invoke(prompt)

print("\nQuestion:", question)
print("\nGemini's Answer:")
print(response.text)