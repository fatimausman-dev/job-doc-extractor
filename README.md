# Job Description Extractor

A small full-stack tool that turns a messy, unstructured job posting into
clean structured JSON — role, seniority, required vs. nice-to-have skills,
salary, location, and remote status — using an LLM (Groq/Llama, OpenAI-compatible).

Built as part of a "learning prompt engineering in public" series.

![screenshot](screenshot.png)
<!-- swap in your actual screenshot before pushing -->

## Stack

- **Backend:** FastAPI (Python) — wraps the LLM call as a real API endpoint
- **Frontend:** Plain HTML/CSS/JS — no framework, no build step
- **LLM:** Groq (Llama 3.3 70B), OpenAI-compatible API

## Project structure

```
job-extractor-full/
├── backend.py         # FastAPI server — the API endpoint + prompt logic
├── index.html          # Frontend — UI, styling, and the fetch() call
├── requirements.txt    # Python dependencies
├── .env.example         # Template for your API key (copy to .env)
├── .gitignore
└── README.md
```

## Setup

### 1. Clone and install
```
git clone <your-repo-url>
cd job-extractor-full
pip install -r requirements.txt
```

### 2. Add your API key
- Get a free key from https://console.groq.com (no credit card required)
- Copy `.env.example` to `.env`
- Paste your key in:
  ```
  GROQ_API_KEY=gsk_your-real-key-here
  ```

### 3. Run the backend
```
python -m uvicorn backend:app --reload --port 8080
```
Leave this running in its own terminal.

> Note: if port 8080 doesn't work on your machine either, try another port
> (e.g. 8888) — just update the port in both the command above and
> `API_URL` inside `index.html` to match.

### 4. Open the frontend
Open `index.html` directly in your browser — no build step needed.

### 5. Try it
Paste a real job posting into the left pane, click "Extract structured data."

## How it works

```
[index.html]  --fetch()-->  [FastAPI /extract endpoint]  -->  [Groq API]
   (browser)                     (backend.py, localhost:8080)
```

The browser never talks to the LLM API directly — it talks to this backend,
which holds the API key. This is the correct pattern for any real product:
**never put an API key in frontend code.**

## The prompt design

The core of this project isn't the web plumbing — it's the prompt. It asks
for a strict JSON shape and includes explicit anti-hallucination rules:

```
Rules:
- If a field isn't mentioned in the text, use null (or "unclear" for enum fields).
- Do not invent information that isn't in the text.
- required_skills should only include skills explicitly listed as required/must-have.
```

Without that last rule, models tend to "fill in" plausible-sounding details
that were never actually in the text — a small instruction that matters a lot.

## UX decisions worth noting

- **Loading state** — the API call takes a few seconds; a scan-line animation
  signals "working," not "broken."
- **Distinct error states** — empty input, API failures, and JSON-parsing
  failures each get a different message, since AI calls fail in more varied
  ways than typical API calls.
- **"Not mentioned" instead of blank fields** — an empty field looks broken;
  an explicit label confirms the extraction worked and the data just wasn't there.

## What's next

- Deploy it live (Render/Railway for backend, Vercel/GitHub Pages for frontend)
- Add prompt chaining: classify document type first, then run the right
  extraction prompt for it
- Add a "copy as JSON" button and upload-from-file support

---

Built while learning prompt engineering — feedback welcome.