import { MessageCircle, Bot } from "lucide-react";

export default function MessageBubble({ role, content, sources }) {
  return (
    <div className={`mb-6 ${role === "user" ? "flex justify-end" : "flex justify-start"}`}>
      <div className={`max-w-[85%] ${role === "user" ? "bubble-user" : "bubble-ai"}`}>
        <div className="flex items-start gap-2 mb-1">
          {role === "assistant" ? (
            <Bot className="w-4 h-4 text-blue-500 mt-0.5" />
          ) : (
            <MessageCircle className="w-4 h-4 text-white mt-0.5" />
          )}
          <span className={`text-xs font-medium ${
            role === "user" ? "text-blue-100" : "text-slate-500"
          }`}>
            {role === "user" ? "Você" : "MachadoAI"}
          </span>
        </div>
        <div className="whitespace-pre-wrap break-words text-sm leading-relaxed">
          {content}
        </div>
        {role === "assistant" && sources && sources.length > 0 && (
          <div className="mt-3">
            <span className="text-[10px] uppercase tracking-wider text-slate-400 font-semibold mb-2 block">
              Fontes citadas
            </span>
            <div className="flex flex-wrap gap-2">
              {sources.map((s) => (
                <span
                  key={s.id}
                  className="px-2 py-1 bg-blue-50 text-blue-700 text-xs rounded-md border border-blue-100 font-mono"
                >
                  [{s.id}]
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
