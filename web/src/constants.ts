import { BookOpen, Search, Bot, LayoutDashboard } from "lucide-react";

export const VARIANTS: { code: string; label: string }[] = [
  { code: "A", label: "Parágrafos (baseline)" },
  { code: "B", label: "Passagens (sem título)" },
   { code: "C", label: "+ Título do capítulo" },
   { code: "D", label: "+ Radicais (stemming)" },
   { code: "E", label: "+ Frases exatas" },
   { code: "F", label: "C + máx. 2 por capítulo" },
   { code: "G", label: "E + máx. 2 por capítulo" },
   { code: "H", label: "Vetor (embeddings)" },
   { code: "I", label: "Híbrida (BM25 + vetor, RRF)" },
   { code: "J", label: "Híbrida (BM25 + vetor, score)" },
   { code: "K", label: "Busca ampla (relaxada / ruído)" },
   { code: "L", label: "Híbrida (radicais + frases + vetor, padrão)" },
];

export const WORK_NAMES: Record<string, string> = {
  DC: "Dom Casmurro",
};

export function workNameFromId(id: string): string {
  const prefix = id.split("-")[0];
  return WORK_NAMES[prefix] || prefix;
}

export function chapterLabel(row: { chapter: number; chapter_title?: string | null }): string {
  const title = row.chapter_title ? ` — ${row.chapter_title}` : "";
  return `Cap. ${row.chapter}${title}`;
}

export function positionLabel(row: {
  first_position?: number | null;
  last_position?: number | null;
}): string {
  const a = row.first_position;
  const b = row.last_position;
  if (a == null && b == null) return "";
  if (a == b) return `p${a}`;
  if (a != null && b != null) return `p${a}..p${b}`;
  return a != null ? `p${a}` : `p${b}`;
}
