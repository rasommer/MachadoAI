import { CheckCircle2, ChevronDown, Info } from "lucide-react";
import { VARIANTS } from "../constants";

export default function VariantSelector({ value, onChange }) {
  return (
    <div className="w-full">
      <div className="flex items-center justify-between mb-2">
        <label className="text-xs font-semibold text-slate-700 uppercase tracking-wider">
          Variante de busca
        </label>
        <span className="text-[10px] text-slate-400 bg-slate-100 px-2 py-0.5 rounded">
          {VARIANTS.find((v) => v.code === value)?.label || value}
        </span>
      </div>
      <select
        className="w-full bg-white border border-slate-200 text-xs pl-3 pr-9 py-2 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none cursor-pointer"
        value={value}
        onChange={(e) => onChange(e.target.value)}
      >
        {VARIANTS.map((v) => (
          <option key={v.code} value={v.code}>
            {v.label}
          </option>
        ))}
      </select>
    </div>
  );
}
