
from langchain_docling import DoclingLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Step 1: Load the PDF
loader = DoclingLoader(file_path="documents/sample.pdf")
documents = loader.load()

print("PDF loaded successfully!")

# Step 2: Initialize the text splitter
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=300,
    chunk_overlap=50
)

# Step 3: Split the document into chunks
chunks = text_splitter.split_documents(documents)

# Step 4: Display the results
print("\n===== CHUNKING COMPLETED =====")
print("Total chunks generated:", len(chunks))

for i, chunk in enumerate(chunks):
    print(f"\n===== CHUNK {i + 1} =====")
    print(chunk.page_content)
    print("Metadata:", chunk.metadata)
