import {
  FileText,
  ChevronRight,
} from "lucide-react";
import {
  workNameFromId,
  chapterLabel,
  positionLabel,
} from "../constants";

function SourceItem({ source }) {
  return (
    <div className="source-card">
      <div className="flex justify-between items-start mb-2">
        <span className="px-2 py-0.5 bg-blue-50 text-blue-700 text-[10px] font-mono rounded-md border border-blue-100">
          [{source.id}]
        </span>
        <ChevronRight className="w-3 h-3 text-slate-400" />
      </div>
      <div className="mb-2">
        <p className="text-xs font-semibold text-slate-900">
          {source.work || workNameFromId(source.id)}
        </p>
        <p className="text-sm text-slate-700">
          {chapterLabel(source)}
        </p>
        {source.position_start != null && (
          <p className="text-[10px] text-slate-500 mt-0.5">
            {positionLabel(source)}
          </p>
        )}
      </div>
      <div className="mt-2">
        <p className="text-xs text-slate-600 italic leading-relaxed line-clamp-3">
          {source.text?.slice(0, 300) || ""}
          {source.text && source.text.length > 300 ? "…" : ""}
        </p>
      </div>
    </div>
  );
}

export default function SourceList({ sources }) {
  if (!sources || sources.length === 0) {
    return null;
  }

  return (
    <div className="mt-8">
      <div className="flex items-center gap-2 mb-3">
        <FileText className="w-4 h-4 text-slate-500" />
        <h3 className="text-sm font-semibold text-slate-900">
          Trechos fonte ({sources.length})
        </h3>
      </div>
      <div className="grid gap-3">
        {sources.map((source) => (
          <SourceItem key={source.id} source={source} />
        ))}
      </div>
    </div>
  );
}
