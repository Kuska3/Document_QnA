import { useState } from "react";
import { ChevronDown, ChevronRight, FileText } from "lucide-react";

export default function CitationCard({ citation, index }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="rounded-lg border border-slate-700/70 bg-slate-900/70 text-xs">
      <button
        type="button"
        onClick={() => setExpanded((prev) => !prev)}
        className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-slate-300 hover:bg-slate-800/60"
      >
        <span className="flex items-center gap-1.5 truncate">
          <FileText className="h-3.5 w-3.5 shrink-0 text-indigo-400" />
          <span className="font-medium text-slate-200">[{index + 1}] {citation.filename}</span>
          {citation.page_number ? (
            <span className="text-slate-400">· p. {citation.page_number}</span>
          ) : null}
        </span>
        <span className="flex items-center gap-2 shrink-0 text-slate-400">
          <span>{Math.round(citation.score * 100)}%</span>
          {expanded ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
        </span>
      </button>
      {expanded && (
        <div className="border-t border-slate-800 px-3 py-2 text-slate-300 leading-relaxed">
          {citation.snippet}
        </div>
      )}
    </div>
  );
}
