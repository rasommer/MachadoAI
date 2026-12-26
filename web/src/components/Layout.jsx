import { BookOpen, Bot, Search, LayoutDashboard, MessageCircle } from "lucide-react";
import { VARIANTS, workNameFromId, chapterLabel, positionLabel } from "../constants";

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex h-screen bg-slate-50">
      {/* Sidebar */}
      <aside className="w-72 bg-white border-r border-slate-200 flex flex-col hidden md:flex">
        <div className="p-6 flex items-center gap-3">
          <BookOpen className="w-8 h-8 text-blue-600" />
          <div>
            <h1 className="font-bold text-lg text-slate-900">MachadoAI</h1>
            <p className="text-xs text-slate-500">Dom Casmurro — RAG</p>
          </div>
        </div>
        <nav className="flex-1 overflow-y-auto p-4 space-y-2">
          <button className="w-full flex items-center gap-3 px-3 py-2 rounded-lg bg-blue-50 text-blue-700 font-medium transition">
            <MessageCircle className="w-5 h-5" />
            <span>Chat</span>
          </button>
          <button className="w-full flex items-center gap-3 px-3 py-2 rounded-lg text-slate-600 hover:bg-slate-100 transition">
            <BookOpen className="w-5 h-5" />
            <span>Obras</span>
          </button>
          <button className="w-full flex items-center gap-3 px-3 py-2 rounded-lg text-slate-600 hover:bg-slate-100 transition">
            <LayoutDashboard className="w-5 h-5" />
            <span>Métricas</span>
          </button>
        </nav>
        <div className="p-4 border-t border-slate-200">
          <p className="text-xs text-slate-400 text-center">
            Machado de Assis • Dom Casmurro
          </p>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 flex flex-col min-w-0">
        <Header />
        <div className="flex-1 overflow-y-auto p-6 md:p-8">{children}</div>
      </main>
    </div>
  );
}

function Header() {
  return (
    <header className="bg-white border-b border-slate-200 p-4 md:p-6 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <Bot className="w-6 h-6 text-blue-600" />
        <div>
          <h2 className="font-semibold text-slate-900">Conversa com MachadoAI</h2>
          <p className="text-xs text-slate-500">Pergunte sobre Dom Casmurro e receba respostas com citações</p>
        </div>
      </div>
      <div className="flex items-center gap-4">
        <Search className="w-5 h-5 text-slate-400 hidden sm:block" />
        <span className="hidden sm:inline-block text-xs text-slate-400">Buscar no corpus</span>
      </div>
    </header>
  );
}
