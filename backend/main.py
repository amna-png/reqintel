import os
import json
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from google import genai
from google.genai import types
from openai import OpenAI
load_dotenv()
app = FastAPI(title="ReqIntel API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
class AnalyzeRequest(BaseModel):
    requirement_text: str
    provider: Optional[str] = "gemini"

class RequirementAnalysis(BaseModel):
    requirement_type: str
    categories: List[str]
    confidence_score: float
    ambiguities: List[str]
    suggested_rewrite: str
    evidence: str

@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": "ReqIntel Backend",
        "gemini_ready": bool(os.getenv("GEMINI_API_KEY")),
        "openrouter_ready": bool(os.getenv("OPENROUTER_API_KEY")),
    }

@app.post("/api/analyze", response_model=RequirementAnalysis)
def analyze_requirement(req: AnalyzeRequest):
    if not req.requirement_text.strip():
        raise HTTPException(status_code=400, detail="Requirement text cannot be empty.")

    prompt = f"""
    Analyze the following software requirement and return ONLY valid JSON matching this exact schema:
    {{
      "requirement_type": "Functional" or "Non-Functional",
      "categories": list from ["Functional", "Security", "Performance", "Usability", "Reliability", "Maintainability", "Compliance"],
      "confidence_score": float between 0.0 and 1.0,
      "ambiguities": list of vague words, missing actors, or unclear terms found,
      "suggested_rewrite": "clear, testable rewrite of the requirement",
      "evidence": "exact quote from the input supporting this classification"
    }}

    Requirement: "{req.requirement_text}"
    """
    try:
        data = None
        if req.provider != "openrouter" and os.getenv("GEMINI_API_KEY"):
            gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
            for model_name in ["gemini-3.5-flash-lite", "gemini-3.5-flash"]:
                try:
                    response = gemini_client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=RequirementAnalysis,
                            temperature=0.1,
                        ),
                    )
                    data = json.loads(response.text)
                    break
                except Exception:
                    continue

        if data is None and os.getenv("OPENROUTER_API_KEY"):
            or_client = OpenAI(
                base_url="https://openrouter.ai",
                api_key=os.getenv("OPENROUTER_API_KEY"),
            )
            completion = or_client.chat.completions.create(
                model="openrouter/free",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
            )
            raw = completion.choices[0].message.content.strip()
            raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            data = json.loads(raw)

        if data is None:
            raise HTTPException(status_code=503, detail="All AI providers are temporarily busy. Please try again.")

        if not data.get("evidence"):
            data["evidence"] = req.requirement_text.strip()

        return RequirementAnalysis(**data)

        data = json.loads(response.text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

