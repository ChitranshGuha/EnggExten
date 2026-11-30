from memory.vector_store import add_memory
from llm import generate

EXTRACT_PROMPT = (
    "From the exchange below, extract durable facts about Dev worth remembering "
    "long-term (preferences, personal facts, decisions, goals). "
    "Output each as a short standalone sentence, ONE per line. "
    "If there is nothing worth saving, output exactly: NONE\n\n"
    "Dev said: {user}\nDex replied: {reply}"
)

def ingest(user_text:str,reply:str)->list[str]:
    prompt = EXTRACT_PROMPT.format(user=user_text,reply=reply)
    raw = generate(prompt,system="You extract durable facts. Be precise")
    cleaned = raw.strip()
    if not cleaned or cleaned.upper().startswith("NONE"):
        return []
    lines = [s.strip(" -•\t") for s in cleaned.split("\n") if s.strip()]
    lines = [l for l in lines if len(l)>5]
    for l in lines:
        add_memory(l)
    return lines
    
    