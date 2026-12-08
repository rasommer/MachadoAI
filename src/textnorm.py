import re
import unicodedata

STOPWORDS = {
    "a",
    "o",
    "as",
    "os",
    "um",
    "uma",
    "de",
    "do",
    "da",
    "dos",
    "das",
    "em",
    "no",
    "na",
    "nos",
    "nas",
    "e",
    "ou",
    "que",
    "com",
    "por",
    "para",
    "se",
    "sobre",
    "como",
    "foi",
    "ao",
    "aos",
    "pelo",
    "pela",
    "qual",
    "quais",
    "quem",
    "ele",
    "ela",
    "mais",
    "mas",
}


def strip_accents(text: str) -> str:
    return "".join(
        ch
        for ch in unicodedata.normalize("NFD", text)
        if unicodedata.category(ch) != "Mn"
    )


def normalize(text: str) -> str:
    """minúsculas, sem acentos, só letras/números/espaços."""
    text = strip_accents(text.lower())
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def build_match_query(question: str) -> str:
    """Transforma a pergunta numa expressão FTS5 segura (termos entre aspas, ligados por OR)."""
    terms = [
        t for t in normalize(question).split() if t not in STOPWORDS and len(t) > 2
    ]
    return " OR ".join(f'"{t}"' for t in terms)


# ---------- radicalização (stemming) em português ----------
# Requer:  pip install snowballstemmer

_stemmer = None


def _get_stemmer():
    global _stemmer
    if _stemmer is None:
        import snowballstemmer  # importado aqui: o resto do projeto funciona sem ele

        _stemmer = snowballstemmer.stemmer("portuguese")
    return _stemmer


def words(text: str) -> list[str]:
    """Palavras em minúsculas, COM acentos (o stemmer em português precisa deles)."""
    return re.findall(r"[^\W\d_]+", text.lower())


def stem_words(ws: list[str]) -> list[str]:
    return [strip_accents(s) for s in _get_stemmer().stemWords(ws)]


def stem_text(text: str) -> str:
    return " ".join(stem_words(words(text)))


def build_stem_query(question: str, with_phrases: bool = False) -> str:
    """Consulta FTS5 sobre radicais. Com with_phrases, acrescenta frases de 2 e 3 palavras
    (ex.: "jose dias", "olhos de ressaca"), que valem mais quando aparecem juntas no texto."""
    ws = words(question)
    stems = stem_words(ws)
    keep = [
        i for i, w in enumerate(ws) if strip_accents(w) not in STOPWORDS and len(w) > 2
    ]
    clauses: list[str] = []
    seen: set[str] = set()

    def add(expr: str):
        if expr not in seen:
            seen.add(expr)
            clauses.append(f'"{expr}"')

    for i in keep:
        add(stems[i])
    if with_phrases:
        keep_set = set(keep)
        for n in (2, 3):
            for i in range(len(ws) - n + 1):
                if i in keep_set and (i + n - 1) in keep_set:
                    add(" ".join(stems[i : i + n]))
    return " OR ".join(clauses)
