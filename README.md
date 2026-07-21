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

- `main.py` — FastAPI backend. Proxies requests to each provider.
- `public/index.html` — the dashboard UI. On Vercel this is served
  directly by Vercel's CDN; locally, `main.py` serves it too so
  `uv run uvicorn main:app` just works.
- `vercel.json` — tells Vercel to route `/api/*` to the FastAPI
  function and serve everything else (i.e. `public/`) as static files.
- `pyproject.toml` / `requirements.txt` — Python dependencies.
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

## Deploying to Vercel

Vercel can run this directly — it auto-detects `main.py` as a FastAPI
entrypoint and serves everything in `public/` as static files via its CDN,
never touching the Python function for those requests.

1. Push this folder to a GitHub repo (make sure `.env` is in `.gitignore`
   and never committed).
2. Go to vercel.com → New Project → import that repo.
3. Before the first deploy (or after, in Project → Settings →
   Environment Variables), add:
   - `GEMINI_API_KEY`
   - `OPENROUTER_API_KEY`
   - `GROQ_API_KEY`
   - `MISTRAL_API_KEY`
   - optionally `GEMINI_MODEL`, `OPENROUTER_MODEL`, `GROQ_MODEL`,
     `MISTRAL_MODEL` if you want to override the defaults
4. Deploy. Vercel gives you a URL like `your-project.vercel.app` —
   open it and the dashboard should work exactly like it did locally.

Notes specific to Vercel:
- `vercel.json` sets `maxDuration: 60` for the function so slower model
  responses have time to come back. If a provider is still timing out,
  raise this value (Pro plans support longer durations).
- Vercel functions are stateless serverless calls, not a persistent
  server — this is fine for this dashboard since every request is
  independent, but it's worth knowing if you build on top of this later.

## Deploying elsewhere (Render, Railway, Fly.io, a VPS)

These run a real persistent server, so there's no function timeout to
worry about. The important parts wherever you deploy:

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