"""
Mini LLM Council Dashboard - Backend
-------------------------------------
FastAPI server that securely proxies prompt requests to four LLM
providers: Gemini, OpenRouter, Groq, and Mistral.

Why a backend at all?
Real API keys must never live in client-side JavaScript, because
anyone can open DevTools -> Network/Sources and read them straight
out of the page. This server keeps every key in environment
variables (loaded from a local .env file) and only ever sends
prompts out over the network from here, not from the browser.

Run locally:
    pip install -r requirements.txt
    cp .env.example .env      # then fill in your real keys
    uvicorn main:app --reload --port 8000

Then open http://localhost:8000 in your browser.
"""

import os
from typing import Optional

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

load_dotenv()

# ---------------------------------------------------------------
# Configuration - keys are read from environment variables only.
# Never hardcode real keys in this file.
# ---------------------------------------------------------------
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY", "")

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
MISTRAL_MODEL = os.getenv("MISTRAL_MODEL", "mistral-large-latest")

REQUEST_TIMEOUT = 30.0

app = FastAPI(title="Mini LLM Council Dashboard")

# Allow the frontend to call this API even if it's ever served from
# a different origin (e.g. static hosting + separate API host).
# Tighten allow_origins to your real domain before going to production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class PromptRequest(BaseModel):
    prompt: str


def require_key(key: Optional[str], provider: str):
    if not key:
        raise HTTPException(
            status_code=500,
            detail=f"{provider} API key is not configured on the server (.env).",
        )


# ---------------------------------------------------------------
# One function per provider. Each does the real HTTP call using
# the server-side key, and returns plain text.
# ---------------------------------------------------------------

async def call_gemini(prompt: str) -> str:
    require_key(GEMINI_API_KEY, "Gemini")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"

    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        response = await client.post(
            url,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": GEMINI_API_KEY,
            },
            json={"contents": [{"parts": [{"text": prompt}]}]},
        )

    if response.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Gemini error: {response.text}")

    data = response.json()
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError):
        return "No response received from Gemini."


async def call_openrouter(prompt: str) -> str:
    require_key(OPENROUTER_API_KEY, "OpenRouter")
    url = "https://openrouter.ai/api/v1/chat/completions"

    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        response = await client.post(
            url,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            },
            json={
                "model": OPENROUTER_MODEL,
                "messages": [{"role": "user", "content": prompt}],
            },
        )

    if response.status_code != 200:
        raise HTTPException(status_code=502, detail=f"OpenRouter error: {response.text}")

    data = response.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        return "No response received from OpenRouter."


async def call_groq(prompt: str) -> str:
    require_key(GROQ_API_KEY, "Groq")
    url = "https://api.groq.com/openai/v1/chat/completions"

    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        response = await client.post(
            url,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {GROQ_API_KEY}",
            },
            json={
                "model": GROQ_MODEL,
                "messages": [{"role": "user", "content": prompt}],
            },
        )

    if response.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Groq error: {response.text}")

    data = response.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        return "No response received from Groq."


async def call_mistral(prompt: str) -> str:
    require_key(MISTRAL_API_KEY, "Mistral")
    url = "https://api.mistral.ai/v1/chat/completions"

    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        response = await client.post(
            url,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {MISTRAL_API_KEY}",
            },
            json={
                "model": MISTRAL_MODEL,
                "messages": [{"role": "user", "content": prompt}],
            },
        )

    if response.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Mistral error: {response.text}")

    data = response.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        return "No response received from Mistral."


# ---------------------------------------------------------------
# Routes - the frontend calls these, never the providers directly.
# ---------------------------------------------------------------

@app.post("/api/gemini")
async def gemini_endpoint(req: PromptRequest):
    text = await call_gemini(req.prompt)
    return {"response": text}


@app.post("/api/openrouter")
async def openrouter_endpoint(req: PromptRequest):
    text = await call_openrouter(req.prompt)
    return {"response": text}


@app.post("/api/groq")
async def groq_endpoint(req: PromptRequest):
    text = await call_groq(req.prompt)
    return {"response": text}


@app.post("/api/mistral")
async def mistral_endpoint(req: PromptRequest):
    text = await call_mistral(req.prompt)
    return {"response": text}



@app.get("/api/health")
async def health():
    """Simple check to confirm the API is reachable."""
    return {"status": "ok"}


# ---------------------------------------------------------------
# Serve the frontend (public/index.html) for local development only.
# On Vercel, files in public/ are served directly by Vercel's CDN and
# this function never sees that folder at all — mounting it there
# would crash the function on startup. So we only mount it when the
# folder is actually present (i.e. when running locally with uvicorn).
# ---------------------------------------------------------------
import os  # noqa: E402

from fastapi.staticfiles import StaticFiles  # noqa: E402

if os.path.isdir("public"):
    app.mount("/", StaticFiles(directory="public", html=True), name="public")