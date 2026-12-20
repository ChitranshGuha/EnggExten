from memory.vector_store import add_memory
from llm import generate
import re

EXTRACT_PROMPT = (
    "Extract durable facts that Dev explicitly stated about himself in the message below"
    "(job, skills, preferences, goals, plans, decisions).\n"
    "Rules:\n"
    "- Write each fact in third person, starting with 'Dev', example 'Dev works at Quantiphi.'\n"
    "- Only include what Dev literally said. Do NOT guess, infer or add details.\n"
    "- One fact per line. No preamble, no numbering, no commentary.\n"
    "- If there are no such fact, output exactly: NONE\n\n"
    "Dev said: {user}"
)
    # "Dev said: {user}\nDex replied: {reply}"

def ingest(user_text:str,reply:str)->list[str]:
    # prompt = EXTRACT_PROMPT.format(user=user_text,reply=reply)
    prompt = EXTRACT_PROMPT.format(user=user_text)
    raw = generate(prompt,system="You extract durable facts about Dev. Output only the facts. Be precise")
    cleaned = raw.strip()
    if not cleaned or cleaned.upper().startswith("NONE"):
        return []
    facts=[]
    for line in cleaned.split("\n"):
        line = re.sub(r"^\s*(\d+[.)]|[-*•])\s*","",line).strip()
        if len(line)<=5:
            continue
        low = line.lower()
        if low.startswith("here are") or "did not" in low or "not mention" in low:
            continue
        facts.append(line)
    for l in facts:
        add_memory(l)
    return facts
    
    