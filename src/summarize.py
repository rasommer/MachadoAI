"""Detecção de perguntas amplas/temáticas para o modo de resumo.

Uma pergunta é considerada ampla quando abrange vários capítulos ou pede uma
síntese temática (ex.: "ao longo do romance", "de que maneira", "qual é a
relação"). Nessas caixas o sistema busca mais trechos e pede ao LLM uma
resposta sintetizada em vez de uma resposta pontual.
"""

BROAD_MARKERS = (
    "ao longo",
    "de que maneira",
    "como surge",
    "como se desenvolve",
    "tanto em",
    "qual é a relação",
    "qual e a relacao",
    "qual é a teoria",
    "qual e a teoria",
    "qual é o papel",
    "qual e o papel",
    "como é retratada",
    "como e retratada",
    "por que insiste",
)


def is_broad_question(question: str) -> bool:
    q = question.lower()
    return len(q) > 80 or any(m in q for m in BROAD_MARKERS)
