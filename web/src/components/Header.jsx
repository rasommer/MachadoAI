import { Send, X, MoreHorizontal, BarChart2 } from "lucide-react";
import { VARIANTS } from "../constants";

export default function HeaderControls() {
  return (
    <div className="flex items-center gap-2">
      <div className="relative">
        <MoreHorizontal className="w-5 h-5 text-slate-400 absolute left-3 top-3" />
        <select
          className="bg-white border border-slate-200 text-xs pl-9 pr-3 py-1.5 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none cursor-pointer"
          defaultValue="L"
        >
          {VARIANTS.map((v) => (
            <option key={v.code} value={v.code}>
              {v.label}
            </option>
          ))}
        </select>
      </div>
      <div className="flex items-center gap-2 bg-white border border-slate-200 rounded-lg px-3 py-1.5">
        <BarChart2 className="w-4 h-4 text-slate-400" />
        <span className="text-xs font-medium text-slate-700">Híbrida (radicais + frases + vetor)</span>
      </div>
      <button className="text-slate-400 hover:text-slate-600 transition">
        <X className="w-5 h-5" />
      </button>
      <button className="bg-blue-600 hover:bg-blue-700 text-white px-3 py-1.5 rounded-lg text-sm font-medium transition">
        Enviar
      </button>
    </div>
  );
}
