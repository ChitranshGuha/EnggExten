# llm.py
import requests

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.2:3b"

def _ollama_generate(prompt: str, system: str) -> str:
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user",   "content": prompt},
        ],
        "stream": False,
    }
    resp = requests.post(OLLAMA_URL, json=payload, timeout=120)
    resp.raise_for_status()
    data = resp.json()
    return data["message"]["content"]


def generate(prompt: str, system: str = "You are Dex, Dev's engineering copilot.",
             mode: str = "local") -> str:
    if mode == "local":
        return _ollama_generate(prompt, system)
    elif mode == "smart":
        raise NotImplementedError("cloud backend not built yet")   # the parked seam
    else:
        raise ValueError(f"unknown mode: {mode}")
