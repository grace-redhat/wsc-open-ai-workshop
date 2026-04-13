from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import time
import os

from jadran.rag import build_rag_chain
from jadran.agent import run_agent

load_dotenv()

# --- Lifespan: build chains once at startup ---

rag_chains: dict = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Warm up the three RAG chains on startup
    for collection in ["jadranair_policies", "jadranair_faqs", "jadranair_bookings"]:
        rag_chains[collection] = build_rag_chain(collection)
    yield
    # Cleanup (none needed)

app = FastAPI(
    title="Jadran Air Customer Service Assistant",
    description="AI-powered assistant for flight changes, policy Q&A, and delay notifications.",
    version="1.0.0",
    lifespan=lifespan,
)


# --- Request / Response models ---

class AskRequest(BaseModel):
    question: str
    collection: str = "jadranair_policies"

class AskResponse(BaseModel):
    answer: str
    duration_ms: int
    mode: str


# --- Endpoints ---

@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/api/ask", response_model=AskResponse, summary="RAG-grounded answer")
async def ask(req: AskRequest):
    """
    Answer a customer question using RAG over the specified Milvus collection.

    Use this for:
    - Policy questions (collection: jadranair_policies)
    - FAQ lookups (collection: jadranair_faqs)
    - Booking history queries (collection: jadranair_bookings)
    """
    chain = rag_chains.get(req.collection)
    if not chain:
        raise HTTPException(status_code=400, detail=f"Unknown collection: {req.collection}")

    start = time.time()
    answer = chain.invoke(req.question)
    return AskResponse(
        answer=answer,
        duration_ms=int((time.time() - start) * 1000),
        mode="rag",
    )


@app.post("/api/agent", response_model=AskResponse, summary="Agentic answer with live tools")
async def ask_agent(req: AskRequest):
    """
    Answer a customer request using the MCP agent.

    Use this for:
    - Flight status lookups (live data)
    - Rebooking requests
    - Delay notification drafting
    - Multi-step scenarios combining live data + policy context
    """
    start = time.time()
    answer = await run_agent(req.question)
    return AskResponse(
        answer=answer,
        duration_ms=int((time.time() - start) * 1000),
        mode="agent",
    )


# --- Dev entry point ---
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
