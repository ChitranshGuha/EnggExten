from memory.vector_store import add_memory
from llm import generate
import re

EXTRACT_PROMPT = (
    "Extract durable facts DEV STATED ABOUT HIMSELF (job, skills, preferences, goals, decisions).\n"
    "Rules: Output ONLY the facts, one per line. NO preamble, NO numbering, NO commentary. "
    "Do NOT output what Dex said or did. Do NOT output negatives like 'Dev did not mention...'. "
    "If there are no such facts, output exactly: NONE\n\n"
    "Dev said: {user}\nDex replied: {reply}"
)

def ingest(user_text:str,reply:str)->list[str]:
    prompt = EXTRACT_PROMPT.format(user=user_text,reply=reply)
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
    
    