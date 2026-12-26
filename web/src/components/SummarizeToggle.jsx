import { Sparkles } from "lucide-react";

export default function SummarizeToggle({ checked, onChange }) {
  return (
    <div className="flex items-center gap-2 p-3 bg-amber-50 border border-amber-100 rounded-lg">
      <input
        type="checkbox"
        className="w-4 h-4 rounded text-amber-600 focus:ring-amber-500"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
      />
      <div className="flex-1">
        <div className="flex items-center gap-1 text-sm font-medium text-amber-800">
          <Sparkles className="w-4 h-4" />
          Modo resumo (perguntas amplas)
        </div>
        <p className="text-[10px] text-amber-600 mt-0.5">
          Busca mais trechos e sintetiza a resposta
        </p>
      </div>
    </div>
  );
}
