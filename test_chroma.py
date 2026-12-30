
from dotenv import load_dotenv

from langchain_docling import DoclingLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document

# Step 1: Load API key
load_dotenv()

# Step 2: Load PDF
loader = DoclingLoader(file_path="documents/sample.pdf")
documents = loader.load()

print("PDF loaded successfully!")

# Step 3: Split PDF into chunks
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=300,
    chunk_overlap=50
)

chunks = text_splitter.split_documents(documents)

print("Total chunks:", len(chunks))

# Step 4: Initialize Gemini Embeddings
embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001"
)

# Step 5: Prepare clean documents for ChromaDB
# Keep metadata simple and compatible with ChromaDB
clean_chunks = [
    Document(
        page_content=chunk.page_content,
        metadata={
            "source": "documents/sample.pdf",
            "chunk_number": i + 1
        }
    )
    for i, chunk in enumerate(chunks)
]

# Step 6: Initialize ChromaDB
vector_store = Chroma(
    collection_name="pdf_collection",
    embedding_function=embeddings,
    persist_directory="./chroma_db"
)

# Step 7: Store document chunks and embeddings
ids = [f"sample-pdf-{i}" for i in range(len(clean_chunks))]

vector_store.add_documents(
    documents=clean_chunks,
    ids=ids
)

print("\n===== CHROMADB STORAGE COMPLETED =====")
print("Total chunks stored:", len(clean_chunks))

# Step 8: Test similarity search
query = "What is Deep Learning?"

results = vector_store.similarity_search(query, k=3)

print("\n===== SEARCH RESULTS =====")

for i, result in enumerate(results):
    print(f"\nResult {i + 1}:")
    print(result.page_content)
    print("Metadata:", result.metadata)

print("\nChromaDB test completed successfully!")
