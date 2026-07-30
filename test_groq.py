# test_groq.py
# A minimal, standalone test — no FastAPI, no frontend, nothing else.
# If this works, we know the API key + Groq connection is fine, and any
# remaining issue is in backend.py or index.html, not the AI part.

import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.environ.get("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)

response = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=[{"role": "user", "content": "Say hello in one sentence."}],
)

print(response.choices[0].message.content)
