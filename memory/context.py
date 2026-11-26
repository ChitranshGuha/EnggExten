# memory/context.py
from memory.ledger import get_recent
from memory.vector_store import search

RELEVANCE_FLOOR = 0.25   # ignore semantic hits weaker than this

def build_context(session_id: str, user_prompt: str,
                  n_recent: int = 6, k_facts: int = 3) -> str:
    # 1. SHORT-TERM: recent verbatim turns from the Ledger
    recent = get_recent(session_id, n_recent)          # list of rows: role/content/created_at

    # 2. LONG-TERM: semantically relevant facts for THIS prompt
    hits = search(user_prompt, k_facts)                # list of (score, text), best-first

    # 3. Keep only facts above the floor (drop weak/irrelevant matches)
    # TODO: facts = [text for (score, text) in hits if score >= RELEVANCE_FLOOR]
    facts = []
    for a in hits:
        if(a[0]>=RELEVANCE_FLOOR): 
            facts.append(a[1])
    rec = []
    for r in recent:
        l = f"{r['role']}:{r['content']}"
        rec.append(l)
    # 4. FORMAT both into one string block.
    # TODO: build two sections:
    #   "## Relevant facts about Dev\n- fact1\n- fact2 ..."
    #   "## Recent conversation\nuser: ...\nassistant: ..."
    # then return the two joined with a blank line between.
    # "\n".join(["a", "b", "c"])   # → "a\nb\nc"   pass a LIST, get one string
    Final_fact = "## Relevant facts about Dev\n-"+"\n-".join(facts)
    Final_rec = "## Recent conversation\n"+"\n-".join(rec)
    

    return Final_fact + "\n" + Final_rec