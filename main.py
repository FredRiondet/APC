from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="APC HCL Chatbot API", version="0.1.0")


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class ChatResponse(BaseModel):
    response: str
    session_id: str


@app.get("/health")
async def health():
    return {"status": "ok", "service": "apc-hcl-chatbot"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    return ChatResponse(
        response="Bonjour ! Je suis l'assistant APC des HCL. Lancez le workflow 'apc-chatbot-hcl' depuis Vibe Work ou cette interface pour commencer le questionnaire.",
        session_id=request.session_id or "new-session",
    )
