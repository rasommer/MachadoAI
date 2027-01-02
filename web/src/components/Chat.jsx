import { useState, useEffect } from "react";
import { Bot, Info, Loader2, Send } from "lucide-react";
import { chat, health, listWorks } from "../services/api";
import MessageBubble from "./MessageBubble";
import SourceList from "./SourceList";
import VariantSelector from "./VariantSelector";
import SummarizeToggle from "./SummarizeToggle";

export default function Chat() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [variant, setVariant] = useState("L");
  const [mode, setMode] = useState("mono");
  const [work, setWork] = useState("");
  const [selectedWorks, setSelectedWorks] = useState([]);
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
    if (!hasWorkSelection) {
      setError(
        mode === "mono"
          ? "Selecione uma obra para o modo mono-obra."
          : "Selecione ao menos duas obras para o modo multi-obra.",
      );
      return;
    }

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
        mode,
        work: mode === "mono" ? work : null,
        works: mode === "multi" ? selectedWorks : null,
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

  const hasWorkSelection =
    mode === "mono" ? Boolean(work) : selectedWorks.length >= 2;

  const toggleMultiWork = (selectedWork) => {
    setSelectedWorks((current) =>
      current.includes(selectedWork)
        ? current.filter((name) => name !== selectedWork)
        : [...current, selectedWork],
    );
  };

  const selectAllWorks = () => setSelectedWorks(works);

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
              Escolha Mono-obra para focar em um livro ou Multi-obra para
              comparar vários. As respostas incluem citações do texto.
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
        <section className="mb-4 rounded-2xl border border-slate-200 bg-slate-50 p-4">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">
                Onde buscar?
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Selecione um livro ou combine várias obras.
              </p>
            </div>
            <p className="text-xs font-medium text-slate-600" aria-live="polite">
              {mode === "mono"
                ? work
                  ? "1 obra selecionada"
                  : "Nenhuma obra selecionada"
                : `${selectedWorks.length} ${
                    selectedWorks.length === 1
                      ? "obra selecionada"
                      : "obras selecionadas"
                  }`}
            </p>
          </div>

          <fieldset className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
            <legend className="sr-only">Modo de busca</legend>
            <label
              className={`flex cursor-pointer items-start gap-3 rounded-xl border p-3 transition ${
                mode === "mono"
                  ? "border-blue-500 bg-blue-50 ring-1 ring-blue-500"
                  : "border-slate-200 bg-white hover:border-slate-300"
              }`}
            >
              <input
                type="radio"
                name="search-mode"
                value="mono"
                checked={mode === "mono"}
                onChange={() => setMode("mono")}
                disabled={loading}
                className="mt-0.5 accent-blue-600"
              />
              <span>
                <span className="block text-sm font-semibold text-slate-800">
                  Mono-obra
                </span>
                <span className="mt-0.5 block text-xs text-slate-500">
                  Buscar em uma única obra.
                </span>
              </span>
            </label>
            <label
              className={`flex cursor-pointer items-start gap-3 rounded-xl border p-3 transition ${
                mode === "multi"
                  ? "border-blue-500 bg-blue-50 ring-1 ring-blue-500"
                  : "border-slate-200 bg-white hover:border-slate-300"
              }`}
            >
              <input
                type="radio"
                name="search-mode"
                value="multi"
                checked={mode === "multi"}
                onChange={() => setMode("multi")}
                disabled={loading}
                className="mt-0.5 accent-blue-600"
              />
              <span>
                <span className="block text-sm font-semibold text-slate-800">
                  Multi-obra
                </span>
                <span className="mt-0.5 block text-xs text-slate-500">
                  Escolher várias obras para comparar.
                </span>
              </span>
            </label>
          </fieldset>

          <div className="mt-4">
            <div className="mb-2 flex items-center justify-between gap-3">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                Obras disponíveis
              </h3>
              {mode === "multi" && works.length > 0 && (
                <button
                  type="button"
                  onClick={
                    selectedWorks.length === works.length
                      ? () => setSelectedWorks([])
                      : selectAllWorks
                  }
                  disabled={worksLoading || loading}
                  className="text-xs font-medium text-blue-700 hover:text-blue-900 disabled:opacity-50"
                >
                  {selectedWorks.length === works.length
                    ? "Limpar seleção"
                    : "Selecionar todas"}
                </button>
              )}
            </div>
            {worksLoading ? (
              <p className="text-xs text-slate-500">Carregando obras…</p>
            ) : works.length === 0 ? (
              <p className="text-xs text-slate-500">
                Nenhuma obra disponível no corpus.
              </p>
            ) : (
              <>
                <div className="grid max-h-28 grid-cols-1 gap-2 overflow-y-auto sm:grid-cols-2 lg:grid-cols-3">
                  {works.map((name) => {
                    const checked =
                      mode === "mono"
                        ? work === name
                        : selectedWorks.includes(name);
                    return (
                      <label
                        key={name}
                        className={`flex cursor-pointer items-center gap-2 rounded-lg border bg-white px-3 py-2 text-sm transition ${
                          checked
                            ? "border-blue-400 bg-blue-50 text-blue-900"
                            : "border-slate-200 text-slate-700 hover:border-slate-300"
                        }`}
                      >
                        <input
                          type={mode === "mono" ? "radio" : "checkbox"}
                          name={mode === "mono" ? "selected-work" : undefined}
                          checked={checked}
                          onChange={() =>
                            mode === "mono"
                              ? setWork(name)
                              : toggleMultiWork(name)
                          }
                          disabled={loading}
                          className="accent-blue-600"
                        />
                        <span className="truncate">{name}</span>
                      </label>
                    );
                  })}
                </div>
                {mode === "multi" && selectedWorks.length < 2 && (
                  <p className="mt-2 text-xs text-amber-700">
                    Selecione pelo menos duas obras para comparar.
                  </p>
                )}
              </>
            )}
          </div>
        </section>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-12">
          <div className="md:col-span-8">
            <form onSubmit={handleSend} className="relative">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={
                  mode === "mono" && work
                    ? `Pergunte sobre ${work}…`
                    : mode === "multi" && selectedWorks.length > 0
                      ? "Pergunte sobre as obras selecionadas…"
                      : "Escolha as obras antes de perguntar…"
                }
                disabled={loading || worksLoading || !hasWorkSelection}
                className="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-3 text-sm focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none disabled:opacity-60"
              />
              <button
                type="submit"
                disabled={
                  loading ||
                  worksLoading ||
                  !hasWorkSelection ||
                  !input.trim()
                }
                className="absolute right-2 top-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white px-3 py-2 rounded-lg transition"
              >
                <Send className="w-4 h-4" />
              </button>
            </form>
          </div>
          <div className="space-y-3 md:col-span-4">
            <VariantSelector value={variant} onChange={setVariant} />
            <SummarizeToggle checked={summarize} onChange={setSummarize} />
          </div>
        </div>
      </div>
    </div>
  );
}
