# ReqIntel — Project Context & Rules
- **Stack:** Next.js 16 (App Router, TypeScript, Tailwind) in `/frontend` + FastAPI (Python) in `/backend`.
- **Scope:** Written English software requirements only (text, PDF, DOCX, TXT).
- **Core Pipeline:** Ingestion -> Parsing & Segmentation -> NLP Pre-checks -> FAISS Embeddings -> RAG + LLM (Groq/OpenAI/Gemini) -> Structured Pydantic JSON -> Human Review -> RTM & Exports.
- **Strict Rule:** Every AI classification, ambiguity finding, and traceability link MUST include a confidence score, source evidence, and remain a recommendation until human-reviewed.
