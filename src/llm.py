"""Provedor de LLM aberto por configuração (variáveis de ambiente ou arquivo .env).

O provedor de chat é escolhido só por configuração; o índice de busca não muda.
Provedores prontos (sem dependências externas; usa urllib da biblioteca padrão):
  stub    - resposta de teste (útil para validar a pipeline sem API)
  openai  - qualquer endpoint compatível com /chat/completions
            (OpenAI, OpenRouter, LM Studio, llama.cpp, vLLM...)
  ollama  - servidor local do Ollama (/api/chat)

Variáveis de ambiente:
  MACHADO_LLM_PROVIDER     stub | openai | ollama  (padrão: stub)
  MACHADO_LLM_MODEL        nome do modelo
  MACHADO_LLM_API_KEY      chave (provedores compatíveis com OpenAI)
  MACHADO_LLM_BASE_URL     URL base
  MACHADO_LLM_TEMPERATURE  padrão: 0.3
  MACHADO_LLM_MAX_TOKENS   padrão: 1000
  MACHADO_LLM_TIMEOUT      padrão: 60 (segundos)
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping
from urllib import error, request

DEFAULT_ENV_FILE = ".env"
_CITATION_RE = re.compile(r"\[([A-Z][A-Z0-9]{1,7}-\d{3}-p\d{2}(?:\.\.p\d{2})?)\]")


class LLMError(Exception):
    """Erro de configuração ou de chamada ao provedor de LLM."""


@dataclass
class LLMConfig:
    provider: str = "stub"
    model: str = ""
    api_key: str = ""
    base_url: str = ""
    temperature: float = 0.3
    max_tokens: int = 1000
    timeout: float = 60.0

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "LLMConfig":
        e = os.environ if env is None else env
        return cls(
            provider=(e.get("MACHADO_LLM_PROVIDER") or "stub").strip().lower(),
            model=e.get("MACHADO_LLM_MODEL", "").strip(),
            api_key=e.get("MACHADO_LLM_API_KEY", "").strip(),
            base_url=e.get("MACHADO_LLM_BASE_URL", "").strip(),
            temperature=float(e.get("MACHADO_LLM_TEMPERATURE", "0.3")),
            max_tokens=int(e.get("MACHADO_LLM_MAX_TOKENS", "1000")),
            timeout=float(e.get("MACHADO_LLM_TIMEOUT", "60")),
        )


def load_dotenv(path: str | Path = DEFAULT_ENV_FILE) -> None:
    """Carrega um .env simples (KEY=VALUE), sem sobrescrever variáveis já definidas."""
    p = Path(path)
    if not p.exists():
        return
    for raw in p.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def load_config(env_file: str | Path = DEFAULT_ENV_FILE) -> LLMConfig:
    load_dotenv(env_file)
    return LLMConfig.from_env()


class LLMProvider:
    name = "base"

    def __init__(self, config: LLMConfig):
        self.config = config

    def chat(self, messages: list[dict], **kwargs) -> str:
        raise NotImplementedError

    def describe(self) -> str:
        model = self.config.model or self.default_model()
        return f"{self.name} (modelo: {model})"

    def default_model(self) -> str:
        return "?"


class StubProvider(LLMProvider):
    """Responde sem rede, ecoando os IDs de citação que aparecem no contexto."""

    name = "stub"

    def chat(self, messages: list[dict], **kwargs) -> str:
        text = "\n".join(m.get("content", "") for m in messages)
        ids = list(dict.fromkeys(_CITATION_RE.findall(text)))[:5]
        base = "Resposta de teste (stub) da pipeline de RAG."
        if not ids:
            return base
        return f"{base} Fontes: " + " ".join(f"[{i}]" for i in ids)


def _request_json(url: str, payload: dict, headers: dict, timeout: float) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:500]
        raise LLMError(f"HTTP {exc.code} em {url}: {body}") from exc
    except error.URLError as exc:
        raise LLMError(f"falha de rede em {url}: {exc.reason}") from exc


class OpenAICompatibleProvider(LLMProvider):
    """Qualquer endpoint compatível com OpenAI (/chat/completions)."""

    name = "openai"
    DEFAULT_BASE_URL = "https://api.openai.com/v1"
    DEFAULT_MODEL = "gpt-4o-mini"

    def default_model(self) -> str:
        return self.DEFAULT_MODEL

    def chat(self, messages: list[dict], **kwargs) -> str:
        base = (self.config.base_url or self.DEFAULT_BASE_URL).rstrip("/")
        payload = {
            "model": self.config.model or self.DEFAULT_MODEL,
            "messages": messages,
            "temperature": kwargs.get("temperature", self.config.temperature),
            "max_tokens": kwargs.get("max_tokens", self.config.max_tokens),
        }
        headers = {}
        if self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"
        data = _request_json(
            f"{base}/chat/completions", payload, headers, self.config.timeout
        )
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"resposta inesperada da API: {str(data)[:500]}") from exc


class OllamaProvider(LLMProvider):
    """Servidor local do Ollama (/api/chat)."""

    name = "ollama"
    DEFAULT_BASE_URL = "http://localhost:11434"
    DEFAULT_MODEL = "llama3.2"

    def default_model(self) -> str:
        return self.DEFAULT_MODEL

    def chat(self, messages: list[dict], **kwargs) -> str:
        base = (self.config.base_url or self.DEFAULT_BASE_URL).rstrip("/")
        payload = {
            "model": self.config.model or self.DEFAULT_MODEL,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": kwargs.get("temperature", self.config.temperature),
                "num_predict": kwargs.get("max_tokens", self.config.max_tokens),
            },
        }
        data = _request_json(f"{base}/api/chat", payload, {}, self.config.timeout)
        try:
            return data["message"]["content"]
        except (KeyError, TypeError) as exc:
            raise LLMError(f"resposta inesperada do Ollama: {str(data)[:500]}") from exc


PROVIDERS: dict[str, type[LLMProvider]] = {
    StubProvider.name: StubProvider,
    OpenAICompatibleProvider.name: OpenAICompatibleProvider,
    OllamaProvider.name: OllamaProvider,
}


def get_llm(
    provider: str | None = None, config: LLMConfig | None = None
) -> LLMProvider:
    """Fábrica: escolhe o provedor por configuração. Ex.: get_llm("ollama")."""
    cfg = config or load_config()
    name = (provider or cfg.provider).strip().lower()
    if name not in PROVIDERS:
        options = ", ".join(PROVIDERS)
        raise LLMError(f"provedor desconhecido: {name!r}. opções: {options}")
    return PROVIDERS[name](cfg)
