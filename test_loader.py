from langchain_docling import DoclingLoader
file_path = "documents/sample.pdf"
loader = DoclingLoader(file_path=file_path)
documents = loader.load()
print("\n===== DOCUMENT LOADED SUCCESSFULLY =====")
print("Total document sections:", len(documents))
for i, doc in enumerate(documents):
    print(f"\n--- Section {i + 1} ---")
    print(doc.page_content[:500])
    print("Metadata:", doc.metadata)
