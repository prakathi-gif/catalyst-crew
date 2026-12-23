"""Swappable LLM providers with cached responses and a hard $0 budget.

- CachedProvider: replays saved, verified AI runs from results/ai_runs/.
  The demo and the full pipeline use it, so nothing needs an API key.
- OllamaProvider: free local model (http://localhost:11434). Optional.
- Any provider that costs money is refused unless the budget is raised in
  code (it is 0 by owner decision).
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import httpx

from . import ROOT
from .records import Extraction

AI_RUNS = ROOT / "results" / "ai_runs"
PROMPT = ROOT / "prompts" / "extract_v1.md"
MAX_PAID_CALLS = 0  # owner decision: $0 budget


class BudgetExceeded(RuntimeError):
    pass


def prompt_version() -> str:
    return "extract_v1:" + hashlib.sha256(PROMPT.read_bytes()).hexdigest()[:12]


def _key(source_id: str) -> str:
    return source_id.replace("|", "__")


class Provider:
    name = "base"
    paid = False

    def __init__(self):
        if self.paid and MAX_PAID_CALLS <= 0:
            raise BudgetExceeded(f"{self.name} is a paid provider; budget is $0")

    def extract(self, source_id: str, sha256: str, segments: list[tuple[str, str]]) -> Extraction | None:
        raise NotImplementedError


class CachedProvider(Provider):
    name = "cached"

    def __init__(self, directory: Path = AI_RUNS):
        super().__init__()
        self.directory = directory

    def extract(self, source_id, sha256, segments=None):
        p = self.directory / f"{_key(source_id)}.json"
        if not p.exists():
            return None
        ex = Extraction.model_validate_json(p.read_text(encoding="utf-8"))
        if ex.sha256 != sha256:
            # the document changed since the run: the cached answer is stale
            return None
        return ex


class OllamaProvider(Provider):
    """Free local model. Writes its answer to the cache so runs are repeatable."""
    name = "ollama"

    def __init__(self, model: str | None = None, host: str | None = None, cache: Path = AI_RUNS):
        super().__init__()
        self.model = model or os.environ.get("LLM_MODEL", "llama3.1")
        self.host = host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")
        self.cache = cache

    def extract(self, source_id, sha256, segments):
        cached = CachedProvider(self.cache).extract(source_id, sha256)
        if cached:
            return cached
        doc = "\n\n".join(f"[loc: {loc}]\n{text}" for loc, text in segments)
        body = {"model": self.model, "format": "json", "stream": False,
                "messages": [{"role": "system", "content": PROMPT.read_text(encoding="utf-8")},
                             {"role": "user", "content": f"source_id={source_id}\nsha256={sha256}\n\n{doc}"}]}
        r = httpx.post(f"{self.host}/api/chat", json=body, timeout=1800)
        r.raise_for_status()
        data = json.loads(r.json()["message"]["content"])
        data.update(source_id=source_id, sha256=sha256, extractor=f"ai-ollama-{self.model}",
                    prompt_version=prompt_version())
        ex = Extraction.model_validate(data)
        self.cache.mkdir(parents=True, exist_ok=True)
        (self.cache / f"{_key(source_id)}.json").write_text(ex.model_dump_json(indent=2), encoding="utf-8")
        return ex


def get_provider(name: str | None = None) -> Provider:
    name = name or os.environ.get("LLM_PROVIDER", "cached")
    return {"cached": CachedProvider, "ollama": OllamaProvider}[name]()
