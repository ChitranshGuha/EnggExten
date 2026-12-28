from memory.vector_store import add_memory
from llm import generate
import re

EXTRACT_PROMPT = (
    "Extract durable facts that Dev explicitly stated about himself in the message below"
    "(job, skills, preferences, goals, plans, decisions).\n"
    "Rules:\n"
    "- Write each fact in third person, starting with 'Dev', example 'Dev <verb> <detail>'\n"
    "- Only include what Dev literally said. Do NOT guess, infer or add details.\n"
    "- Only save facts that will be true and useful weeks from now (job, people, preferences, goals, plans)\n"
    "- A question is NOT a fact. One-off action and pleasantries are NOT facts\n"
    "- One fact per line. No preamble, no numbering, no commentary.\n"
    "- Most messages contain zero or one fact. When in doubt, output NONE\n"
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
        if low.startswith("here are") or low.startswith("dev said") or "did not" in low or "not mention" in low:
            continue
        facts.append(line)
    for l in facts:
        add_memory(l)
    return facts
    
    