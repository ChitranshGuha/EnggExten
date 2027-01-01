# server.py
import os
import secrets
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials 
import requests
from pydantic import BaseModel
from engine import chat
from fastapi.responses import FileResponse
from memory.ledger import init_db
from memory.vector_store import init_vectors
from memory.summarizer import init_summaries

app = FastAPI(title="Dex")
init_db()
init_vectors()
init_summaries()

load_dotenv()
DEX_TOKEN = os.environ.get("DEX_TOKEN")
if not DEX_TOKEN:
    raise RuntimeError("DEX_TOKEN is not set, add it to .env :]")
bearer = HTTPBearer(auto_error=False)

def require_token(creds: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if creds is None or secrets.compare_digest(creds.credentials,DEX_TOKEN):
        raise HTTPException(status_code=401,detail="Invalid or missing token",headers={"WWW-Authenticate":"Bearer"})

# --- Pydantic models: typed shapes for the request & response ---
class ChatRequest(BaseModel):
    session_id: str
    text: str

class ChatResponse(BaseModel):
    reply: str

@app.get("/")
def index():
    return FileResponse("static/index.html")

# --- The endpoint ---
@app.post("/chat", response_model=ChatResponse, dependencies=[Depends(require_token)])
def chat_endpoint(req: ChatRequest) -> ChatResponse:
    try:
        reply = chat(req.session_id, req.text)
        return ChatResponse(reply=reply)
    except requests.exceptions.RequestException as e:
        # TODO: the LLM/Ollama is unreachable or has no model.
        #       Instead of crashing, raise a clean HTTP error:
        raise HTTPException(status_code=503, detail="Dex's brain (LLM) is unavailable.")
