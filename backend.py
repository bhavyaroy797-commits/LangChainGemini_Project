
from pathlib import Path
from uuid import uuid4
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from langchain_google_genai import (
    ChatGoogleGenerativeAI,
    GoogleGenerativeAIEmbeddings
)
from langchain_chroma import Chroma
from langchain_neo4j import Neo4jGraph
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter


# -------------------------------
# 1. Load environment variables
# -------------------------------

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


# -------------------------------
# 2. Initialize Gemini
# -------------------------------

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    temperature=0
)

embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001"
)


# -------------------------------
# 3. Connect to ChromaDB
# -------------------------------

vector_store = Chroma(
    persist_directory=str(BASE_DIR / "chroma_db"),
    embedding_function=embeddings
)


# -------------------------------
# 4. Connect to Neo4j
# -------------------------------

graph = Neo4jGraph(
    url=__import__("os").getenv("NEO4J_URI"),
    username=__import__("os").getenv("NEO4J_USERNAME"),
    password=__import__("os").getenv("NEO4J_PASSWORD"),
    database="eec36516"
)

# -------------------------------
# 5. Create FastAPI app
# -------------------------------

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str


# -------------------------------
# 6. Chat endpoint (RAG)
# -------------------------------

@app.post("/chat")
def chat(request: ChatRequest):

    try:
        # Search relevant PDF content in Chroma
        documents = vector_store.similarity_search(
            request.message,
            k=3
        )

        context = "\n\n".join(
            document.page_content for document in documents
        )

        # Get relationships from Neo4j
        graph_data = graph.query("""
            MATCH (a)-[r]->(b)
            RETURN
                properties(a) AS source,
                type(r) AS relationship,
                properties(b) AS target
            LIMIT 20
        """)

        # Combine PDF and graph information
        prompt = f"""
        You are a helpful AI assistant.

        Answer the question using only the information
        provided below.

        If the answer is not available, say:
        "I do not know."

        PDF CONTEXT:
        {context}

        KNOWLEDGE GRAPH DATA:
        {graph_data}

        QUESTION:
        {request.message}

        ANSWER:
        """

        response = llm.invoke(prompt)

        return {
        "answer": response.text
   }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# -------------------------------
# 7. PDF upload endpoint
# -------------------------------

@app.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...)):

    try:
        # Check filename
        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="No file selected."
            )

        # Check PDF extension
        if not file.filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400,
                detail="Please upload a PDF file."
            )

        # Create uploads folder
        upload_folder = BASE_DIR / "uploads"
        upload_folder.mkdir(exist_ok=True)

        # Create a unique filename
        safe_filename = Path(file.filename).name
        unique_filename = f"{uuid4().hex}_{safe_filename}"

        file_path = upload_folder / unique_filename

        # Save uploaded PDF
        file_content = await file.read()

        if not file_content:
            raise HTTPException(
                status_code=400,
                detail="The uploaded PDF is empty."
            )

        with open(file_path, "wb") as f:
            f.write(file_content)

        # Load PDF
        loader = PyPDFLoader(str(file_path))
        documents = loader.load()

        if not documents:
            raise HTTPException(
                status_code=400,
                detail="No readable pages found in the PDF."
            )

        # Split PDF into chunks
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50
        )

        chunks = splitter.split_documents(documents)

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No readable text found in the PDF."
            )

        # Store chunks in ChromaDB
        vector_store.add_documents(chunks)

        return {
            "message": "PDF uploaded successfully!",
            "filename": safe_filename,
            "pages": len(documents),
            "chunks": len(chunks)
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
