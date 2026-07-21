# Mini LLM Council Dashboard

A small dashboard that sends one prompt to four LLM providers — Gemini,
OpenRouter, Groq, and Mistral — and shows all four answers side by side,
plus a Suggestions section, a Final Verdict, and the raw JSON output.

## Why there's a backend

Real API keys must never sit in client-side JavaScript. Anyone who opens
this page can view its source or the Network tab in DevTools and read
anything embedded there — including API keys, which would then be usable
by anyone, on your bill. Since you're planning to share or deploy this,
the four provider keys live only in a `.env` file on the server. The
browser only ever talks to your own backend at `/api/...`, and the
backend is the only thing that talks to Gemini, OpenRouter, Groq, and
Mistral.

```
Browser (index.html)  --->  Your backend (main.py)  --->  Gemini / OpenRouter / Groq / Mistral
        no keys here              keys live here
```

## Files

- `main.py` — FastAPI backend. Proxies requests to each provider and
  serves the frontend.
- `static/index.html` — the dashboard UI (place it in a `static/` folder
  next to `main.py`, which is already done in this download).
- `requirements.txt` — Python dependencies.
- `.env.example` — template for your real keys. Copy to `.env`.

## Run it locally

### Using uv (recommended)

```bash
uv sync
cp .env.example .env
# now open .env and paste in your real Gemini / OpenRouter / Groq / Mistral keys
uv run uvicorn main:app --reload --port 8000
```

### Using pip

```bash
pip install -r requirements.txt
cp .env.example .env
# now open .env and paste in your real Gemini / OpenRouter / Groq / Mistral keys
uvicorn main:app --reload --port 8000
```

Then open `http://localhost:8000` in your browser.

## Deploying it so others can use it

Any host that can run a Python/FastAPI app works (Render, Railway, Fly.io,
a VPS, etc.). The important part wherever you deploy:

1. Set `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `GROQ_API_KEY`, and
   `MISTRAL_API_KEY` as environment variables / secrets in your hosting
   platform's dashboard — do not put a `.env` file with real keys into a
   public GitHub repo.
2. Add `.env` to your `.gitignore` if you push this to git.
3. If you ever host the frontend and backend on different domains, update
   `BACKEND_BASE_URL` near the top of the `<script>` in `index.html` to
   point at your API's full URL, and restrict `allow_origins` in
   `main.py`'s CORS settings to that exact frontend domain instead of `"*"`.

## Notes on models

Each provider's default model is set in `main.py` / `.env.example` and can
be changed without touching the fetch logic:

- Gemini: `gemini-2.0-flash`
- OpenRouter: `openai/gpt-4o-mini` (OpenRouter can route to almost any
  model — swap the slug for any model it supports)
- Groq: `llama-3.3-70b-versatile`
- Mistral: `mistral-large-latest`