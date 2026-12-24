import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import { Loader2, Send, Sparkles } from "lucide-react";
import CitationCard from "./CitationCard.jsx";

export default function ChatWindow({ messages, loading, hasDocuments, onAsk }) {
  const [input, setInput] = useState("");
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const submit = (e) => {
    e?.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || loading) return;
    setInput("");
    onAsk(trimmed);
  };

  return (
    <main className="flex flex-1 flex-col bg-slate-950">
      <div className="flex-1 overflow-y-auto p-6">
        {messages.length === 0 ? (
          <div className="mx-auto flex h-full max-w-xl flex-col items-center justify-center text-center">
            <div className="rounded-2xl bg-indigo-500/10 p-4 text-indigo-400">
              <Sparkles className="h-8 w-8" />
            </div>
            <h2 className="mt-4 text-xl font-semibold text-white">
              Ask anything about your documents
            </h2>
            <p className="mt-2 text-sm text-slate-400">
              {hasDocuments
                ? "Your documents are indexed and ready. Ask a question below to get grounded answers with source citations."
                : "Upload a PDF, DOCX, TXT, or Markdown file on the left to get started immediately."}
            </p>
          </div>
        ) : (
          <div className="mx-auto max-w-3xl space-y-6">
            {messages.map((msg, idx) => (
              <div
                key={msg.id || idx}
                className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
              >
                <div
                  className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm ${
                    msg.role === "user"
                      ? "bg-indigo-600 text-white"
                      : "border border-slate-800 bg-slate-900 text-slate-100"
                  }`}
                >
                  {msg.role === "assistant" ? (
                    <div className="prose prose-invert prose-sm max-w-none leading-relaxed">
                      <ReactMarkdown>{msg.content}</ReactMarkdown>
                    </div>
                  ) : (
                    <p className="whitespace-pre-wrap">{msg.content}</p>
                  )}

                  {msg.citations && msg.citations.length > 0 && (
                    <div className="mt-3 space-y-1.5 border-t border-slate-800 pt-3">
                      <p className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
                        Sources
                      </p>
                      {msg.citations.map((citation, cIdx) => (
                        <CitationCard key={cIdx} citation={citation} index={cIdx} />
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {loading && (
              <div className="flex justify-start">
                <div className="flex items-center gap-2 rounded-2xl border border-slate-800 bg-slate-900 px-4 py-3 text-sm text-slate-300">
                  <Loader2 className="h-4 w-4 animate-spin text-indigo-400" />
                  <span>Searching documents & generating answer...</span>
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      <form onSubmit={submit} className="border-t border-slate-800 bg-slate-900/50 p-4">
        <div className="mx-auto flex max-w-3xl items-end gap-3">
          <textarea
            rows={1}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                submit();
              }
            }}
            placeholder={
              hasDocuments
                ? "Ask a question about your uploaded documents..."
                : "Upload a document first, then ask a question..."
            }
            className="max-h-36 flex-1 resize-none rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 text-sm text-slate-100 placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={!input.trim() || loading}
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-indigo-600 text-white transition hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-40"
            title="Send question"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
      </form>
    </main>
  );
}
