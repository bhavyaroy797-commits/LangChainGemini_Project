from pathlib import Path
from dotenv import load_dotenv

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

# Load environment variables
load_dotenv(Path(__file__).resolve().parent / ".env")

# Initialize embeddings
embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001"
)

# Connect to existing Chroma database
vector_store = Chroma(
    persist_directory="./chroma_db",
    embedding_function=embeddings
)

# Ask a question
question = "What is Machine Learning?"

# Retrieve relevant PDF chunks
results = vector_store.similarity_search(question, k=3)

print("Question:", question)
print("\nRetrieved information:\n")

for result in results:
    print(result.page_content)
    print("--------------------")