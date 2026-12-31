
from pathlib import Path
from uuid import uuid4
import os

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
from langsmith import traceable


# --------------------------------
# 1. Load environment variables
# --------------------------------

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


# --------------------------------
# 2. Initialize Gemini
# --------------------------------

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    temperature=0
)

embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001"
)


# --------------------------------
# 3. Connect to ChromaDB
# --------------------------------

vector_store = Chroma(
    persist_directory=str(BASE_DIR / "chroma_db"),
    embedding_function=embeddings
)


# --------------------------------
# 4. Connect to Neo4j
# --------------------------------

graph = Neo4jGraph(
    url=os.getenv("NEO4J_URI"),
    username=os.getenv("NEO4J_USERNAME"),
    password=os.getenv("NEO4J_PASSWORD"),
    database="eec36516"
)


# --------------------------------
# 5. Create FastAPI application
# --------------------------------

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str


# --------------------------------
# 6. Trace Chroma retrieval
# --------------------------------

@traceable(name="Chroma PDF Retrieval")
def retrieve_pdf_chunks(question):

    results = vector_store.similarity_search_with_score(
        question,
        k=3
    )

    return results


# --------------------------------
# 7. Trace Neo4j query
# --------------------------------

NEO4J_QUERY = """
MATCH (a)-[r]->(b)
RETURN
    properties(a) AS source,
    type(r) AS relationship,
    properties(b) AS target
LIMIT 20
"""


@traceable(name="Neo4j Knowledge Graph Query")
def retrieve_graph_data():

    return graph.query(NEO4J_QUERY)


# --------------------------------
# 8. Chat endpoint with source details
# --------------------------------

@app.post("/chat")
def chat(request: ChatRequest):

    try:
        # Retrieve relevant PDF chunks
        results = retrieve_pdf_chunks(request.message)

        documents = [item[0] for item in results]

        context = "\n\n".join(
            document.page_content for document in documents
        )

        # Prepare source information
        retrieval_details = []
        total_lines = 0

        for index, (document, distance) in enumerate(results):

            metadata = document.metadata

            page_number = metadata.get("page")

            if page_number is not None:
                page_number = int(page_number) + 1

            lines = len(document.page_content.splitlines())
            total_lines += lines

            retrieval_details.append({
                "retrieved_result": index + 1,
                "chunk_id": metadata.get(
                    "chunk_id",
                    f"Existing chunk - result {index + 1}"
                ),
                "source": Path(
                    metadata.get("source", "Unknown PDF")
                ).name,
                "page": page_number,
                "lines_read": lines,
                "retrieved_text": document.page_content,
                "chroma_distance": float(distance)
            })

        # Retrieve Neo4j graph information
        graph_data = retrieve_graph_data()

        # Build prompt
        prompt = f"""
You are a helpful AI assistant.

Answer the question using only the information provided below.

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

        # Ask Gemini
        response = llm.invoke(prompt)

        return {
            "answer": response.text,
            "user_query": request.message,
            "chroma_query": request.message,
            "chunks_retrieved": len(documents),
            "total_lines_read": total_lines,
            "retrieval_details": retrieval_details,
            "neo4j_query": NEO4J_QUERY,
            "neo4j_records_count": len(graph_data),
            "neo4j_results": graph_data
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# --------------------------------
# 9. PDF upload endpoint
# --------------------------------

@app.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...)):

    try:
        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="No file selected."
            )

        if not file.filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400,
                detail="Please upload a PDF file."
            )

        upload_folder = BASE_DIR / "uploads"
        upload_folder.mkdir(exist_ok=True)

        safe_filename = Path(file.filename).name
        upload_id = uuid4().hex

        unique_filename = f"{upload_id}_{safe_filename}"
        file_path = upload_folder / unique_filename

        file_content = await file.read()

        if not file_content:
            raise HTTPException(
                status_code=400,
                detail="The uploaded PDF is empty."
            )

        with open(file_path, "wb") as f:
            f.write(file_content)

        # Load PDF pages
        loader = PyPDFLoader(str(file_path))
        documents = loader.load()

        if not documents:
            raise HTTPException(
                status_code=400,
                detail="No readable pages found."
            )

        # Split into chunks
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50
        )

        chunks = splitter.split_documents(documents)

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No readable text found."
            )

        # Add source and chunk metadata
        for index, chunk in enumerate(chunks):

            chunk.metadata["chunk_id"] = (
                f"{upload_id}_{index + 1}"
            )

            chunk.metadata["original_filename"] = safe_filename

        # Store in ChromaDB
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
