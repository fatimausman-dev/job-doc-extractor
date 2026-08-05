# backend.py — v2
# Now handles TWO document types: job descriptions AND resumes.
# Flow: classify the document first, then route to the right extraction prompt,
# then validate the result before sending it back. This is the "chaining prompts"
# pattern from course 2, applied to a real use case.

import os
import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.environ.get("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)

app = FastAPI(title="Document Extractor API (v2 — JD + Resume)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ExtractRequest(BaseModel):
    document_text: str


# ---------------------------------------------------------------------------
# STEP 1: CLASSIFICATION
# Before extracting anything, figure out what kind of document this is.
# This is the "Classification" lesson from course 2 — route based on category.
# ---------------------------------------------------------------------------

def classify_document(text: str) -> str:
    prompt = f"""Classify the document below into exactly ONE of these categories:
- "job_description"
- "resume"
- "other"

Respond with ONLY the category word, nothing else. No punctuation, no explanation.

Document:
\"\"\"
{text}
\"\"\"
"""
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    category = response.choices[0].message.content.strip().lower()

    # Guard against the model returning something unexpected
    # (e.g. extra words, wrong casing) — default safely to "other".
    if category not in ["job_description", "resume", "other"]:
        return "other"
    return category


# ---------------------------------------------------------------------------
# STEP 2A: JOB DESCRIPTION EXTRACTION (this is your original v1 prompt)
# ---------------------------------------------------------------------------

def build_jd_prompt(text: str) -> str:
    return f"""You are a data extraction assistant. Extract structured information
from the job description below.

Return ONLY a valid JSON object with this exact shape, no other text:

{{
  "doc_type": "job_description",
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
{text}
\"\"\"
"""


# ---------------------------------------------------------------------------
# STEP 2B: RESUME EXTRACTION (a new prompt, different fields entirely)
# ---------------------------------------------------------------------------

def build_resume_prompt(text: str) -> str:
    return f"""You are a data extraction assistant. Extract structured information
from the resume below.

Return ONLY a valid JSON object with this exact shape, no other text:

{{
  "doc_type": "resume",
  "candidate_name": string or null,
  "years_experience": string or null,
  "most_recent_role": string or null,
  "skills": string[],
  "education": string or null,
  "location": string or null
}}

Rules:
- If a field isn't mentioned in the text, use null.
- Do not invent information that isn't in the text.
- skills should only include skills explicitly listed in the resume.

Resume:
\"\"\"
{text}
\"\"\"
"""


# ---------------------------------------------------------------------------
# STEP 3: VALIDATION
# Before trusting the model's output, do a basic sanity check.
# This is the "Check Outputs" lesson from course 2.
# ---------------------------------------------------------------------------

def validate_result(result: dict, doc_type: str) -> list[str]:
    warnings = []

    if doc_type == "job_description":
        if not result.get("role_title"):
            warnings.append("No role title was found — extraction may be incomplete.")
        if not result.get("required_skills"):
            warnings.append("No required skills were found — double check the input.")

    elif doc_type == "resume":
        if not result.get("candidate_name"):
            warnings.append("No candidate name was found — extraction may be incomplete.")
        if not result.get("skills"):
            warnings.append("No skills were found — double check the input.")

    return warnings


# ---------------------------------------------------------------------------
# THE MAIN ENDPOINT — ties all three steps together
# ---------------------------------------------------------------------------

@app.post("/extract")
def extract(req: ExtractRequest):
    text = req.document_text.strip()

    if not text:
        raise HTTPException(status_code=400, detail="Document text is empty.")

    try:
        # Step 1: classify
        doc_type = classify_document(text)

        # If it's neither a JD nor a resume, don't try to extract anything —
        # just tell the user clearly instead of forcing bad output.
        if doc_type == "other":
            return {
                "doc_type": "other",
                "message": "This doesn't look like a job description or a resume. "
                           "Please paste one of those to extract structured data."
            }

        # Step 2: route to the correct extraction prompt based on type
        if doc_type == "job_description":
            prompt = build_jd_prompt(text)
        else:  # resume
            prompt = build_resume_prompt(text)

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
        )
        raw_text = response.choices[0].message.content
        clean = raw_text.replace("```json", "").replace("```", "").strip()
        result = json.loads(clean)

        # Step 3: validate before returning
        warnings = validate_result(result, doc_type)
        if warnings:
            result["_warnings"] = warnings

        return result

    except json.JSONDecodeError:
        raise HTTPException(
            status_code=502,
            detail="The AI response couldn't be parsed. Try again, or try shorter input.",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")


@app.get("/health")
def health():
    return {"status": "ok"}