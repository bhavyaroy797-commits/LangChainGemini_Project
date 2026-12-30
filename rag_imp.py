from dotenv import load_dotenv
from langchain_docling import DoclingLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import (GoogleGenerativeAIEmbeddings,ChatGoogleGenerativeAI)
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.documents import Document

# Load environment variables
load_dotenv()


# STEP 1: Load PDF
loader = DoclingLoader("documents/sample.pdf")
documents = loader.load()

print("PDF loaded successfully!")


# STEP 2: Split documents
splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,
    chunk_overlap=50
)

chunks = splitter.split_documents(documents)

print("Total chunks:", len(chunks))


# STEP 3: Create embeddings
embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001"
)



# STEP 4: Store in ChromaDB

# Clean Docling metadata before storing
clean_chunks = []

for i, chunk in enumerate(chunks):
    clean_doc = Document(
        page_content=chunk.page_content,
        metadata={
            "source": "documents/sample.pdf",
            "chunk_number": i + 1
        }
    )

    clean_chunks.append(clean_doc)

vectorstore = Chroma(
    collection_name="pdf_rag_collection",
    embedding_function=embeddings,
    persist_directory="./chroma_db"
)

ids = [f"sample-pdf-{i}" for i in range(len(clean_chunks))]

vectorstore.add_documents(
    documents=clean_chunks,
    ids=ids
)

print("Documents stored in ChromaDB successfully!")



# STEP 5: Create retriever
retriever = vectorstore.as_retriever(
    search_kwargs={"k": 3}
)


# STEP 6: Define prompt
prompt = ChatPromptTemplate.from_template("""
Answer the question using only the context below.

If the answer is not available in the context,
say that you do not know.

Context:
{context}

Question:
{question}
""")


# STEP 7: Retrieve relevant documents
print("\n===== PDF QUESTION ANSWERING =====")

while True:

    question = input("\nAsk a question (type exit to quit): ")

    if question.lower().strip() == "exit":
        print("Goodbye!")
        break

    if not question.strip():
        continue

    retrieved_docs = retriever.invoke(question)

    context = "\n\n".join(
        doc.page_content for doc in retrieved_docs
    )


    # STEP 8: Generate answer
    llm = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite"
    )

    chain = prompt | llm

    response = chain.invoke({
        "context": context,
        "question": question
    })

    print("\nGemini's Answer:")
    print(response.content)
