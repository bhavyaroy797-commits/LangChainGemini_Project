from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_docling import DoclingLoader
from langchain_core.prompts import ChatPromptTemplate
load_dotenv()
llm=ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")

#this loads pdf
loader=DoclingLoader(file_path="documents/sample.pdf")
documents = loader.load()
document_text = "\n".join(doc.page_content for doc in documents)
print("\nPDF loaded successfully!")
print("You can now ask questions about your PDF.")
prompt = ChatPromptTemplate.from_messages([("system", """You are a document question-answering assistant.Answer the user's question using the provided document.
If the answer is not present in the document,clearly say that the document does not contain the answer.Keep your answers simple and accurate.
Document:
    {context}
    """),
    ("human", "{question}")
])
chain = prompt | llm
while True:
    question = input("\nAsk a question (type exit to quit): ")
    if question.lower() == "exit":
        print("Goodbye!")
        break
    if not question.strip():
        continue
    response = chain.invoke({"context": document_text,"question": question})
    print("\nGemini's Answer:")
    print(response.content)
