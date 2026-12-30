from pathlib import Path
from dotenv import load_dotenv

from langchain_google_genai import (
    GoogleGenerativeAIEmbeddings,
    ChatGoogleGenerativeAI
)
from langchain_chroma import Chroma

# Load environment variables
load_dotenv(Path(__file__).resolve().parent / ".env")

# Initialize embeddings
embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001"
)

# Connect to Chroma
vector_store = Chroma(
    persist_directory="./chroma_db",
    embedding_function=embeddings
)

# Initialize Gemini
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    temperature=0
)

# Ask a question
question = "What is Machine Learning?"

# Retrieve relevant information
results = vector_store.similarity_search(question, k=3)

# Combine retrieved text
context = "\n\n".join(
    document.page_content for document in results
)

# Create prompt
prompt = f"""
Answer the question using ONLY the information given below.

If the answer is not available in the context,
respond with: I do not know.

Context:
{context}

Question:
{question}

Answer:
"""

# Generate answer
response = llm.invoke(prompt)

print("\nQuestion:", question)
print("\nGemini's Answer:")
print(response.content)