
import { useState } from "react";
import "./App.css";

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [file, setFile] = useState(null);
  const [uploadStatus, setUploadStatus] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);

  // Send a chat message
  const sendMessage = async (e) => {
    e.preventDefault();

    if (!input.trim() || loading) return;

    const userMessage = input.trim();

    setMessages((prev) => [
      ...prev,
      { sender: "user", text: userMessage },
    ]);

    setInput("");
    setLoading(true);

    try {
      const response = await fetch("https://mini-chatbot-backend-z452.onrender.com", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ message: userMessage }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Something went wrong.");
      }

      setMessages((prev) => [
        ...prev,
        { sender: "bot", text: data.answer },
      ]);
    } catch (error) {
      setMessages((prev) => [
        ...prev,
        { sender: "bot", text: "Error: " + error.message },
      ]);
    } finally {
      setLoading(false);
    }
  };

  // Upload a PDF
  const uploadPDF = async () => {
    if (!file) {
      setUploadStatus("Please select a PDF first.");
      return;
    }

    setUploading(true);
    setUploadStatus("");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch(
        "http://127.0.0.1:8000/upload-pdf",
        {
          method: "POST",
          body: formData,
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "PDF upload failed.");
      }

      setUploadStatus(
        `${data.message} ${data.pages} pages processed and ${data.chunks} chunks stored in ChromaDB.`
      );

      setFile(null);

      const fileInput = document.getElementById("pdf-upload");
      if (fileInput) fileInput.value = "";

    } catch (error) {
      setUploadStatus("Upload error: " + error.message);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="app">
      <h1>AI PDF Chatbot</h1>

      {/* PDF Upload Section */}
      <div className="upload-section">
        <h2>Upload Your PDF</h2>

        <input
          id="pdf-upload"
          type="file"
          accept=".pdf,application/pdf"
          onChange={(e) => {
            setFile(e.target.files[0] || null);
            setUploadStatus("");
          }}
        />

        <button onClick={uploadPDF} disabled={uploading}>
          {uploading ? "Uploading..." : "Upload PDF"}
        </button>

        {uploadStatus && (
          <p className="upload-status">{uploadStatus}</p>
        )}
      </div>

      {/* Chat Section */}
      <div className="chat-section">
        <h2>Chat with Your Documents</h2>

        <div className="chat-box">
          {messages.map((message, index) => (
            <div
              key={index}
              className={`message ${message.sender}`}
            >
              <strong>
                {message.sender === "user" ? "You: " : "AI: "}
              </strong>
              {message.text}
            </div>
          ))}

          {loading && (
            <div className="message bot">
              AI is thinking...
            </div>
          )}
        </div>

        <form onSubmit={sendMessage} className="chat-form">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question about your PDF..."
          />

          <button type="submit" disabled={loading}>
            Send
          </button>
        </form>
      </div>
    </div>
  );
}

export default App;
