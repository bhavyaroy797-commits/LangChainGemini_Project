import { useState } from "react";

const API_URL = "https://mini-chatbot-backend-z452.onrender.com";

function App() {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [status, setStatus] = useState("");

  // Send message to chatbot
  const sendMessage = async (e) => {
    e.preventDefault();

    if (!message.trim() || loading) return;

    const userMessage = message.trim();

    setMessages((prev) => [
      ...prev,
      { sender: "user", text: userMessage },
    ]);

    setMessage("");
    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          message: userMessage,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || data.error || "Chat request failed");
      }

      setMessages((prev) => [
        ...prev,
        {
          sender: "bot",
          text: data.answer || "No answer received.",
          details: data,
        },
      ]);
    } catch (error) {
      setMessages((prev) => [
        ...prev,
        {
          sender: "bot",
          text: `Error: ${error.message}`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  // Upload PDF
  const uploadPDF = async () => {
    if (!file) {
      setStatus("Please select a PDF first.");
      return;
    }

    if (
      file.type !== "application/pdf" &&
      !file.name.toLowerCase().endsWith(".pdf")
    ) {
      setStatus("Please select a valid PDF file.");
      return;
    }

    setUploading(true);
    setStatus("Uploading PDF...");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch(`${API_URL}/upload-pdf`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || data.error || "Upload failed");
      }

      setStatus(
        `Successfully uploaded ${data.filename || file.name}! ` +
        `${data.chunks ?? 0} chunks stored in ChromaDB.`
      );

      setFile(null);
    } catch (error) {
      setStatus(`Upload failed: ${error.message}`);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div style={styles.page}>
      <div style={styles.container}>
        <header style={styles.header}>
          <h1 style={styles.heading}>AI PDF Chatbot</h1>
          <p style={styles.subtitle}>
            Upload a PDF and ask questions about its content.
          </p>
        </header>

        {/* PDF Upload */}
        <section style={styles.uploadBox}>
          <h2>Upload PDF</h2>

          <input
            type="file"
            accept=".pdf,application/pdf"
            onChange={(e) => {
              setFile(e.target.files[0] || null);
              setStatus("");
            }}
          />

          <button
            onClick={uploadPDF}
            disabled={!file || uploading}
            style={styles.uploadButton}
          >
            {uploading ? "Uploading..." : "Upload PDF"}
          </button>

          {status && <p style={styles.status}>{status}</p>}
        </section>

        {/* Chat */}
        <section style={styles.chatBox}>
          <h2>Chat with your PDF</h2>

          <div style={styles.messages}>
            {messages.length === 0 && (
              <p style={styles.welcome}>
                Hello! Upload a PDF and ask me anything about it.
              </p>
            )}

            {messages.map((item, index) => (
              <div
                key={index}
                style={{
                  ...styles.message,
                  alignSelf:
                    item.sender === "user" ? "flex-end" : "flex-start",
                  background:
                    item.sender === "user" ? "#dbeafe" : "#f1f5f9",
                }}
              >
                <strong>
                  {item.sender === "user" ? "You" : "AI"}:
                </strong>

                <div style={{ whiteSpace: "pre-wrap" }}>
                  {item.text}
                </div>

                {/* Retrieval information */}
                {item.sender === "bot" && item.details && (
                  <details style={styles.details}>
                    <summary style={styles.summary}>
                      View answer retrieval details
                    </summary>

                    <div style={styles.detailContent}>
                      <h4>1. Query Information</h4>
                      <p><strong>User query:</strong> {item.details.user_query || "Not available"}</p>
                      <p><strong>ChromaDB query:</strong> {item.details.chroma_query || "Not available"}</p>

                      <h4>2. ChromaDB Retrieval</h4>
                      <p><strong>Chunks retrieved:</strong> {item.details.chunks_retrieved ?? 0}</p>
                      <p><strong>Total lines read:</strong> {item.details.total_lines_read ?? 0}</p>

                      {Array.isArray(item.details.retrieval_details) &&
                        item.details.retrieval_details.map((chunk, chunkIndex) => (
                          <div key={chunkIndex} style={styles.chunkBox}>
                            <h4>Retrieved Chunk {chunkIndex + 1}</h4>
                            <p><strong>Chunk ID:</strong> {chunk.chunk_id || "Not available"}</p>
                            <p><strong>Source:</strong> {chunk.source || "Not available"}</p>
                            <p><strong>Page:</strong> {chunk.page ?? "Not available"}</p>
                            <p><strong>Lines read:</strong> {chunk.lines_read ?? 0}</p>
                            <p><strong>Chroma distance:</strong> {chunk.chroma_distance ?? "Not available"}</p>

                            <p><strong>Retrieved text:</strong></p>
                            <pre style={styles.chunkText}>
                              {chunk.retrieved_text || "No text available"}
                            </pre>
                          </div>
                        ))}

                      <h4>3. Neo4j Knowledge Graph</h4>
                      <p><strong>Neo4j query:</strong></p>
                      <pre style={styles.queryText}>
                        {item.details.neo4j_query || "Not available"}
                      </pre>

                      <p>
                        <strong>Graph records retrieved:</strong>{" "}
                        {item.details.neo4j_records_count ?? 0}
                      </p>

                      <pre style={styles.queryText}>
                        {JSON.stringify(item.details.neo4j_results || [], null, 2)}
                      </pre>
                    </div>
                  </details>
                )}
              </div>
            ))}

            {loading && <p>AI is thinking...</p>}
          </div>

          <form onSubmit={sendMessage} style={styles.inputArea}>
            <input
              type="text"
              placeholder="Ask a question..."
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              style={styles.input}
              disabled={loading}
            />

            <button
              type="submit"
              disabled={loading || !message.trim()}
              style={styles.sendButton}
            >
              Send
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}

const styles = {
  page: {
    minHeight: "100vh",
    background: "#eef2ff",
    padding: "30px 15px",
    fontFamily: "Arial, sans-serif",
  },
  container: {
    maxWidth: "850px",
    margin: "auto",
  },
  header: {
    textAlign: "center",
    marginBottom: "25px",
  },
  heading: {
    color: "#1e3a8a",
    marginBottom: "8px",
  },
  subtitle: {
    color: "#64748b",
  },
  uploadBox: {
    background: "white",
    padding: "22px",
    borderRadius: "12px",
    marginBottom: "20px",
    boxShadow: "0 2px 8px #00000010",
  },
  chatBox: {
    background: "white",
    padding: "22px",
    borderRadius: "12px",
    boxShadow: "0 2px 8px #00000010",
  },
  messages: {
    minHeight: "350px",
    maxHeight: "550px",
    overflowY: "auto",
    display: "flex",
    flexDirection: "column",
    gap: "12px",
    padding: "12px",
    background: "#f8fafc",
    borderRadius: "8px",
    marginBottom: "15px",
  },
  welcome: {
    color: "#64748b",
    textAlign: "center",
    margin: "auto",
  },
  message: {
    maxWidth: "95%",
    padding: "12px",
    borderRadius: "10px",
    lineHeight: "1.5",
    overflowWrap: "anywhere",
  },
  inputArea: {
    display: "flex",
    gap: "10px",
  },
  input: {
    flex: 1,
    minWidth: 0,
    padding: "12px",
    border: "1px solid #cbd5e1",
    borderRadius: "8px",
    fontSize: "15px",
  },
  uploadButton: {
    marginLeft: "10px",
    padding: "11px 18px",
    background: "#2563eb",
    color: "white",
    border: "none",
    borderRadius: "8px",
    cursor: "pointer",
  },
  sendButton: {
    padding: "12px 20px",
    background: "#2563eb",
    color: "white",
    border: "none",
    borderRadius: "8px",
    cursor: "pointer",
  },
  status: {
    color: "#334155",
    marginTop: "12px",
  },
  details: {
    marginTop: "15px",
    borderTop: "1px solid #cbd5e1",
    paddingTop: "10px",
  },
  summary: {
    cursor: "pointer",
    color: "#1d4ed8",
    fontWeight: "bold",
  },
  detailContent: {
    fontSize: "13px",
    overflowWrap: "anywhere",
  },
  chunkBox: {
    background: "white",
    border: "1px solid #cbd5e1",
    borderRadius: "8px",
    padding: "12px",
    marginTop: "12px",
  },
  chunkText: {
    whiteSpace: "pre-wrap",
    overflowWrap: "anywhere",
    background: "#f8fafc",
    padding: "10px",
    borderRadius: "6px",
  },
  queryText: {
    whiteSpace: "pre-wrap",
    overflowWrap: "anywhere",
    overflowX: "auto",
    background: "#e2e8f0",
    padding: "10px",
    borderRadius: "6px",
  },
};

export default App;