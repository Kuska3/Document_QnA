import { useRef, useState } from "react";
import { FileText, Loader2, Trash2, Upload, RotateCcw, CheckSquare, Square } from "lucide-react";

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function Sidebar({
  documents,
  selectedDocIds,
  onToggleDoc,
  onUpload,
  onDeleteDoc,
  onClearSession,
  uploading,
  uploadError,
}) {
  const inputRef = useRef(null);
  const [dragging, setDragging] = useState(false);

  const handleFiles = (files) => {
    if (!files || files.length === 0) return;
    Array.from(files).forEach((file) => onUpload(file));
  };

  return (
    <aside className="flex h-full w-80 shrink-0 flex-col border-r border-slate-800 bg-slate-900/90">
      <div className="border-b border-slate-800 p-4">
        <h1 className="text-lg font-semibold text-white">Document Q&A</h1>
        <p className="mt-0.5 text-xs text-slate-400">
          Open access · Nothing is saved after you leave
        </p>
      </div>

      <div className="p-4">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            handleFiles(e.dataTransfer.files);
          }}
          onClick={() => inputRef.current?.click()}
          className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-5 text-center transition ${
            dragging
              ? "border-indigo-400 bg-indigo-500/10"
              : "border-slate-700 bg-slate-950/50 hover:border-slate-500"
          }`}
        >
          {uploading ? (
            <Loader2 className="h-7 w-7 animate-spin text-indigo-400" />
          ) : (
            <Upload className="h-7 w-7 text-indigo-400" />
          )}
          <p className="mt-2 text-sm font-medium text-slate-200">
            {uploading ? "Indexing document..." : "Drop files or click to upload"}
          </p>
          <p className="mt-1 text-xs text-slate-400">PDF, DOCX, TXT, Markdown</p>
          <input
            ref={inputRef}
            type="file"
            multiple
            accept=".pdf,.docx,.txt,.md"
            className="hidden"
            onChange={(e) => {
              handleFiles(e.target.files);
              e.target.value = "";
            }}
          />
        </div>

        {uploadError && (
          <div className="mt-3 rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-xs text-red-300">
            {uploadError}
          </div>
        )}
      </div>

      <div className="flex-1 overflow-y-auto px-4 pb-4">
        <div className="mb-2 flex items-center justify-between text-xs font-medium uppercase tracking-wider text-slate-400">
          <span>Documents ({documents.length})</span>
          {selectedDocIds.length > 0 && (
            <span className="text-indigo-400">{selectedDocIds.length} filtered</span>
          )}
        </div>

        {documents.length === 0 ? (
          <p className="rounded-lg border border-slate-800 bg-slate-950/40 p-4 text-center text-xs text-slate-500">
            No documents uploaded yet.
          </p>
        ) : (
          <ul className="space-y-2">
            {documents.map((doc) => {
              const selected = selectedDocIds.includes(doc.id);
              return (
                <li
                  key={doc.id}
                  className="group flex items-start justify-between gap-2 rounded-lg border border-slate-800 bg-slate-950/60 p-2.5"
                >
                  <button
                    type="button"
                    onClick={() => onToggleDoc(doc.id)}
                    className="flex min-w-0 flex-1 items-start gap-2 text-left"
                    title="Filter Q&A to this document"
                  >
                    {selected ? (
                      <CheckSquare className="mt-0.5 h-4 w-4 shrink-0 text-indigo-400" />
                    ) : (
                      <Square className="mt-0.5 h-4 w-4 shrink-0 text-slate-600 group-hover:text-slate-400" />
                    )}
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-medium text-slate-200">
                        {doc.filename}
                      </p>
                      <div className="mt-0.5 flex items-center gap-2 text-xs text-slate-400">
                        <span>{formatBytes(doc.file_size)}</span>
                        <span>·</span>
                        <span>{doc.chunk_count} chunks</span>
                      </div>
                    </div>
                  </button>
                  <button
                    type="button"
                    onClick={() => onDeleteDoc(doc.id)}
                    className="rounded p-1 text-slate-500 hover:bg-slate-800 hover:text-red-400"
                    title="Remove document"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </div>

      <div className="border-t border-slate-800 p-4">
        <button
          type="button"
          onClick={onClearSession}
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-700 bg-slate-800/70 px-3 py-2 text-sm font-medium text-slate-200 transition hover:bg-slate-800 hover:text-white"
        >
          <RotateCcw className="h-4 w-4" />
          Clear Session
        </button>
      </div>
    </aside>
  );
}
