# llm.py
import requests
import os

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.2:3b"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "openai/gpt-oss-120b"

def _groq_generate(prompt: str, system: str) -> str:
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set, add it to .env")
    payload = {
        "model":GROQ_MODEL,
        "messages":[
            {"role":"system","content":system},
            {"role":"user","content":prompt},
        ],
    }
    respgroq = requests.post(GROQ_URL,json=payload,timeout=60,headers={"Authorization":f"Bearer {api_key}"})
    respgroq.raise_for_status()
    data = respgroq.json()
    return data["choices"][0]["message"]["content"]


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
        return _groq_generate(prompt,system)
        # raise NotImplementedError("cloud backend not built yet")   # the parked seam
    else:
        raise ValueError(f"unknown mode: {mode}")
