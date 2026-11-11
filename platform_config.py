"""Environment contract from the organizers' sample_submission/solution.py."""
from __future__ import annotations
from dataclasses import dataclass
import math
import os
from pathlib import Path


def env(name: str, default: str = "") -> str:
    value = os.getenv(name, "").strip()
    return default if not value or value == name else value


def env_int(name: str, default: int, low: int, high: int) -> int:
    try:
        return max(low, min(high, int(env(name))))
    except ValueError:
        return default


def env_float(name: str, default: float) -> float:
    try:
        value = float(env(name))
        return max(0.0, min(2.0, value)) if math.isfinite(value) else default
    except ValueError:
        return default


@dataclass(frozen=True, repr=False)
class PlatformConfig:
    data_dir: Path
    api_base: str
    llm_key: str
    embed_key: str
    rerank_key: str
    llm_model: str
    emb_model: str
    reranker_model: str
    top_k: int
    reranker_top_n: int
    max_tokens: int
    max_workers: int
    temperature: float
    chunker: str
    run_timeout_seconds: int
    use_embeddings: bool
    use_reranker: bool

    @classmethod
    def from_env(cls):
        key = env("LLM_API_KEY") or env("OPENAI_API_KEY")
        return cls(
            data_dir=Path(env("DATA_DIR", "data")),
            api_base=(env("LLM_BASE_URL") or env("BASE_URL") or env("OPENAI_BASE_URL")).rstrip("/"),
            llm_key=key,
            embed_key=env("EMBEDDER_API_KEY") or key,
            rerank_key=env("RERANKER_API_KEY") or key,
            llm_model=env("LLM_MODEL") or env("GEN_MODEL") or env("OPENAI_MODEL", "deepseek/deepseek-v4.1-flash"),
            emb_model=env("EMB_MODEL", "baai/bge-m3"),
            reranker_model=env("RERANKER_MODEL", "cohere/rerank-5-fast"),
            # Keep a wider context than the educational sample (4 -> 2).
            top_k=env_int("TOP_K", 6, 1, 8),
            reranker_top_n=env_int("RERANKER_TOP_N", 5, 1, 5),
            max_tokens=env_int("MAX_TOKENS", 1024, 128, 8192),
            max_workers=env_int("MAX_WORKERS", 2, 1, 8),
            temperature=env_float("TEMPERATURE", 0.0),
            chunker=env("CHUNKER", "common"),
            run_timeout_seconds=env_int("RUN_TIMEOUT_SECONDS", 1100, 1, 1100),
            use_embeddings=env("USE_EMBEDDINGS", "1").lower() not in {"0", "false", "no"},
            use_reranker=env("USE_RERANKER", "1").lower() not in {"0", "false", "no"},
        )
