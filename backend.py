# backend.py
# A small FastAPI server that exposes the extraction logic as a real API endpoint.
# Run this, then open index.html in your browser (or serve it) to use the UI.

import os
import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()  

# Groq is OpenAI-compatible, so we use the same OpenAI SDK,
client = OpenAI(
    api_key=os.environ.get("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)

app = FastAPI(title="Job Description Extractor API")

# Allow the frontend (running on a different local port/file) to call this API.
# In a real deployed product you'd restrict this to your actual frontend's domain.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ExtractRequest(BaseModel):
    job_description: str


def build_prompt(job_description: str) -> str:
    return f"""You are a data extraction assistant. Extract structured information
from the job description below.

Return ONLY a valid JSON object with this exact shape, no other text:

{{
  "role_title": string,
  "seniority": "junior" | "mid" | "senior" | "lead" | "unclear",
  "required_skills": string[],
  "nice_to_have_skills": string[],
  "salary_range": string or null,
  "location": string or null,
  "remote": "remote" | "hybrid" | "onsite" | "unclear"
}}

Rules:
- If a field isn't mentioned in the text, use null (or "unclear" for enum fields).
- Do not invent information that isn't in the text.
- required_skills should only include skills explicitly listed as required/must-have.

Job description:
\"\"\"
{job_description}
\"\"\"
"""


@app.post("/extract")
def extract(req: ExtractRequest):
    if not req.job_description.strip():
        # UX detail: a clear, specific error the frontend can show directly
        # to the user, instead of a generic 500 error.
        raise HTTPException(status_code=400, detail="Job description text is empty.")

    prompt = build_prompt(req.job_description)

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
        )
        raw_text = response.choices[0].message.content
        clean = raw_text.replace("```json", "").replace("```", "").strip()
        result = json.loads(clean)
        return result

    except json.JSONDecodeError:
        # UX detail: if the model returns something that isn't valid JSON,
        # tell the user clearly instead of silently failing or crashing.
        raise HTTPException(
            status_code=502,
            detail="The AI response couldn't be parsed. Try again, or try shorter input.",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")


@app.get("/health")
def health():
    return {"status": "ok"}