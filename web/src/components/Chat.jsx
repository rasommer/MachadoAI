import { useState, useEffect } from "react";
import { Send, Loader2, X, Trash2 } from "lucide-react";
import { chat, health, listWorks } from "../services/api";
import MessageBubble from "./MessageBubble";
import SourceList from "./SourceList";
import VariantSelector from "./VariantSelector";
import SummarizeToggle from "./SummarizeToggle";

export default function Chat() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [variant, setVariant] = useState("J");
  const [work, setWork] = useState("");
  const [works, setWorks] = useState([]);
  const [worksLoading, setWorksLoading] = useState(true);
  const [summarize, setSummarize] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([health(), listWorks()])
      .then(([, availableWorks]) => {
        setWorks(availableWorks);
        setError(null);
      })
      .catch(() =>
        setError("Servidor indisponível. Inicie o backend em http://localhost:8000"),
      )
      .finally(() => setWorksLoading(false));
  }, []);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: input,
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setLoading(true);
    setError(null);

    try {
      const result = await chat({
        question: input,
        variant,
        limit: summarize ? 10 : 5,
        summarize,
        work: work || null,
      });

      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: result.answer,
          sources: (result.sources || []).map((s) => ({
            id: s.id,
            work: s.work,
            chapter: s.chapter,
            chapter_title: s.chapter_title,
            text: s.text,
          })),
          variant: result.variant_used,
        },
      ]);
    } catch (err) {
      setError(err.message || "Erro ao enviar mensagem");
    } finally {
      setLoading(false);
    }
  };

  const clearChat = () => {
    setMessages([]);
    setError(null);
  };

  return (
    <div className="flex flex-col h-full">
      {/* Error banner */}
      {error && (
        <div className="bg-amber-50 border border-amber-200 text-amber-800 px-4 py-3 rounded-lg text-sm mb-4 flex items-start gap-3">
          <Info className="w-4 h-4 mt-0.5 flex-shrink-0" />
          <div>
            <p className="font-medium">{error}</p>
            <p className="text-[10px] mt-1">
              Rode: <code className="bg-amber-100 px-1 py-0.5 rounded">uvicorn src.server:app --reload --port 8000</code>
            </p>
          </div>
          <button
            onClick={clearChat}
            className="ml-2 text-amber-600 hover:text-amber-800 text-xs underline"
          >
            Dispensar
          </button>
        </div>
      )}

      {/* Messages area */}
      <div className="flex-1 overflow-y-auto p-4 md:p-6 space-y-6">
        {messages.length === 0 && (
          <div className="h-full flex flex-col items-center justify-center text-slate-400">
            <Bot className="w-16 h-16 mb-3 opacity-30" />
            <p className="text-lg">Bem-vindo ao MachadoAI</p>
            <p className="text-sm mt-2 max-w-xs text-center">
              Selecione uma obra para filtrar ou pesquise em todas. As respostas
              trazem citações do texto.
            </p>
          </div>
        )}
        {messages.map((msg) => (
          <MessageBubble
            key={msg.id}
            role={msg.role}
            content={msg.content}
            sources={msg.sources}
          />
        ))}
        {loading && (
          <MessageBubble
            id="loading"
            role="assistant"
            content=""
          >
            <div className="flex items-center gap-2 text-slate-500 text-sm mt-2">
              <Loader2 className="w-4 h-4 animate-spin" />
              Processando…
            </div>
          </MessageBubble>
        )}
      </div>

      {/* Input area */}
      <div className="border-t border-slate-200 bg-white p-4 md:p-6">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-4">
          <div className="md:col-span-9">
            <form onSubmit={handleSend} className="relative">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={
                  work ? `Pergunte sobre ${work}…` : "Pergunte sobre as obras…"
                }
                disabled={loading}
                className="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-3 text-sm focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none disabled:opacity-60"
              />
              <button
                type="submit"
                disabled={loading || !input.trim()}
                className="absolute right-2 top-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white px-3 py-2 rounded-lg transition"
              >
                <Send className="w-4 h-4" />
              </button>
            </form>
          </div>
          <div className="md:col-span-3">
            <label
              htmlFor="work-filter"
              className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-2"
            >
              Obra
            </label>
            <select
              id="work-filter"
              value={work}
              onChange={(e) => setWork(e.target.value)}
              disabled={worksLoading || loading}
              className="w-full bg-white border border-slate-200 text-xs px-3 py-2 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none cursor-pointer disabled:opacity-60"
            >
              <option value="">Todas as obras</option>
              {works.map((name) => (
                <option key={name} value={name}>
                  {name}
                </option>
              ))}
            </select>
            <VariantSelector value={variant} onChange={setVariant} />
            <SummarizeToggle checked={summarize} onChange={setSummarize} />
          </div>
        </div>
      </div>
    </div>
  );
}

import { Bot, Info } from "lucide-react";
