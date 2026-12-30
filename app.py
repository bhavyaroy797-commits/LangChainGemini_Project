
import os
import tempfile
import streamlit as st

from dotenv import load_dotenv
from langchain_docling import DoclingLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import (
    GoogleGenerativeAIEmbeddings,
    ChatGoogleGenerativeAI
)
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

st.title("PDF Question Answering using RAG")

# Step 1: Upload PDF
uploaded_file = st.file_uploader("Upload your PDF", type="pdf")

if uploaded_file:

    if st.button("Process PDF"):

        # Step 2: Load PDF
        with tempfile.NamedTemporaryFile(
            delete=False, suffix=".pdf"
        ) as temp:
            temp.write(uploaded_file.getvalue())
            pdf_path = temp.name

        try:
            loader = DoclingLoader(file_path=pdf_path)
            documents = loader.load()
        finally:
            os.remove(pdf_path)

        # Step 3: Split documents
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50
        )
        chunks = splitter.split_documents(documents)

        # Step 4: Create embeddings
        embeddings = GoogleGenerativeAIEmbeddings(
            model="models/gemini-embedding-001"
        )

        # Step 5: Store in ChromaDB
        vectorstore = Chroma.from_documents(
            documents=chunks,
            embedding=embeddings,
            collection_name="pdf_rag_collection"
        )

        st.session_state.vectorstore = vectorstore
        st.success("PDF processed successfully!")
        st.write("Total chunks:", len(chunks))

# Step 6: Define prompt
prompt = ChatPromptTemplate.from_template("""
Answer the question using only the context below.

If the answer is not available in the context,
say that you do not know.

Context:
{context}

Question:
{question}
""")

# Step 7: Retrieve relevant documents
if "vectorstore" in st.session_state:

    question = st.text_input("Ask a question about your PDF")

    if st.button("Get Answer") and question:

        retriever = st.session_state.vectorstore.as_retriever(
            search_kwargs={"k": 3}
        )

        retrieved_docs = retriever.invoke(question)

        context = "\n\n".join(
            doc.page_content for doc in retrieved_docs
        )

        # Step 8: Generate answer
        llm = ChatGoogleGenerativeAI(
            model="gemini-3.5-flash-lite"
        )

        chain = prompt | llm

        response = chain.invoke({
            "context": context,
            "question": question
        })

        st.subheader("Gemini's Answer")
        st.write(response.content)