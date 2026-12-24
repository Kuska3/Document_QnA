import { useState } from "react";
import { Menu, X } from "lucide-react";
import Sidebar from "./components/Sidebar.jsx";
import ChatWindow from "./components/ChatWindow.jsx";
import {
  askQuestion,
  clearSession,
  deleteDocument,
  uploadDocument,
} from "./api/client.js";

export default function App() {
  const [documents, setDocuments] = useState([]);
  const [selectedDocIds, setSelectedDocIds] = useState([]);
  const [messages, setMessages] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const [asking, setAsking] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const handleUpload = async (file) => {
    setUploadError("");
    setUploading(true);
    try {
      const doc = await uploadDocument(file);
      setDocuments((prev) => [doc, ...prev]);
    } catch (err) {
      setUploadError(err.message || "Failed to upload document.");
    } finally {
      setUploading(false);
    }
  };

  const handleDeleteDoc = async (docId) => {
    try {
      await deleteDocument(docId);
      setDocuments((prev) => prev.filter((d) => d.id !== docId));
      setSelectedDocIds((prev) => prev.filter((id) => id !== docId));
    } catch (err) {
      setUploadError(err.message || "Failed to delete document.");
    }
  };

  const handleToggleDoc = (docId) => {
    setSelectedDocIds((prev) =>
      prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId]
    );
  };

  const handleAsk = async (question) => {
    const userMsg = { id: `u-${Date.now()}`, role: "user", content: question };
    setMessages((prev) => [...prev, userMsg]);
    setAsking(true);

    try {
      const res = await askQuestion(question, selectedDocIds);
      setMessages((prev) => [
        ...prev,
        {
          id: res.message_id,
          role: "assistant",
          content: res.answer,
          citations: res.citations || [],
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: "assistant",
          content: `Error: ${err.message || "Could not get an answer."}`,
          citations: [],
        },
      ]);
    } finally {
      setAsking(false);
    }
  };

  const handleClearSession = async () => {
    try {
      await clearSession();
    } catch {
      // Even if backend call fails, reset local UI state cleanly.
    }
    setDocuments([]);
    setSelectedDocIds([]);
    setMessages([]);
    setUploadError("");
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-950 text-slate-100">
      {/* Mobile sidebar toggle */}
      <button
        type="button"
        onClick={() => setSidebarOpen((prev) => !prev)}
        className="fixed left-3 top-3 z-30 rounded-lg border border-slate-700 bg-slate-900 p-2 text-slate-200 md:hidden"
        aria-label="Toggle sidebar"
      >
        {sidebarOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
      </button>

      <div
        className={`${
          sidebarOpen ? "fixed inset-y-0 left-0 z-20 flex" : "hidden"
        } md:static md:flex`}
      >
        <Sidebar
          documents={documents}
          selectedDocIds={selectedDocIds}
          onToggleDoc={handleToggleDoc}
          onUpload={handleUpload}
          onDeleteDoc={handleDeleteDoc}
          onClearSession={handleClearSession}
          uploading={uploading}
          uploadError={uploadError}
        />
      </div>

      <ChatWindow
        messages={messages}
        loading={asking}
        hasDocuments={documents.length > 0}
        onAsk={handleAsk}
      />
    </div>
  );
}
