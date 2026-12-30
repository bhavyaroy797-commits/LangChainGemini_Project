
from dotenv import load_dotenv
from langchain_docling import DoclingLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings

# Step 1: Load API key
load_dotenv()

# Step 2: Load the PDF
loader = DoclingLoader(file_path="documents/sample.pdf")
documents = loader.load()

print("PDF loaded successfully!")

# Step 3: Split document into chunks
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

# Step 5: Convert chunks into numerical vectors
vectors = embeddings.embed_documents(
    [chunk.page_content for chunk in chunks]
)

# Step 6: Display results
print("\n===== EMBEDDINGS GENERATED =====")

print("Total vectors:", len(vectors))

if vectors:
    print("Dimensions per vector:", len(vectors[0]))
    print("First 5 values:", vectors[0][:5])

print("\nEmbedding process completed successfully!")
