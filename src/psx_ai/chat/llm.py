"""Minimal client for a local Ollama server (no internet, no API key)."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass

import requests

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")


@dataclass
class Reply:
    text: str
    seconds: float
    prompt_tokens: int
    output_tokens: int

    @property
    def tokens_per_second(self) -> float:
        return self.output_tokens / self.seconds if self.seconds else 0.0


def chat(model: str, messages: list[dict], temperature: float = 0.2, num_ctx: int = 4096,
         timeout: float = 600) -> Reply:
    t0 = time.perf_counter()
    resp = requests.post(f"{OLLAMA_URL}/api/chat", timeout=timeout, json={
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": temperature, "num_ctx": num_ctx},
    })
    resp.raise_for_status()
    data = resp.json()
    return Reply(
        text=data["message"]["content"].strip(),
        seconds=time.perf_counter() - t0,
        prompt_tokens=data.get("prompt_eval_count", 0),
        output_tokens=data.get("eval_count", 0),
    )


def available_models() -> list[str]:
    resp = requests.get(f"{OLLAMA_URL}/api/tags", timeout=10)
    resp.raise_for_status()
    return sorted(m["name"] for m in resp.json().get("models", []))
