# engine.py
from memory.ledger import add_message
from memory.context import build_context
from llm import generate
from pathlib import Path
from memory.ingest import ingest
from memory.summarizer import summarize_if_needed

# DEX_PERSONA = Path("persona.md").read_text(encoding="utf-8")
DEX_PERSONA = Path("persona1b.md").read_text(encoding="utf-8")
SMART_PERSONA = Path("persona.md").read_text(encoding="utf-8")
SMART_PREFIX = "/smart"

def parse_mode(text:str)->tuple[str,str]:
    if text.startswith(SMART_PREFIX):
        return ("smart",text.removeprefix(SMART_PREFIX).strip())
    else:
        return ("local",text)

def chat(session_id: str, user_text: str, llm=generate) -> str: 
    
    mode,question = parse_mode(user_text)
    if mode == "smart":
            reply = llm(question,system=SMART_PERSONA,mode="smart")
    else:
        # 2. build RAG context for THIS input
        context = build_context(session_id, user_text)

        # 3. compose the system prompt = persona + retrieved context
        system = DEX_PERSONA + "\n\n" + context
        
        # 4. call the (possibly injected) LLM
        reply = llm(user_text, system=system)
        
     # 1. log the user's turn
    add_message(session_id, "user", user_text)

    # 5. log Dex's reply
    add_message(session_id, "assistant", reply)

    summarize_if_needed(session_id)

    #6. Ingest the user text
    ingest(user_text,reply)
    
    # 7. hand it back
    return reply
