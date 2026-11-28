# 🎯 Job Fit & Interview Copilot

A multimodal AI application built with **Python** and **Streamlit** that evaluates how well your resume matches any job posting. Upload a job description screenshot (or paste raw text), parse external resumes via a structured **JSON → Markdown** pipeline, compute a calibrated callback probability, and generate tailored interview preparation or actionable gap analyses.

---

## ✨ Key Features

- **Multimodal Job Description Ingestion:** Extracts structured job requirements, must-have skills, nice-to-haves, and hard dealbreakers from screenshots (`PNG`, `JPG`, `WEBP`) or raw text using **Google Gemini Vision** with automatic local failover to **Ollama (`qwen3-vl:8b`)**.
- **Resume Builder (`File → JSON → Markdown`):** Upload resumes in `.pdf`, `.docx`, `.md`, `.txt`, or image formats, inspect the extracted Pydantic JSON structure, edit the generated Markdown live in the sidebar, download it, or save it as your default resume.
- **Hybrid Resume Evidence Grounding:** Uses `rank-bm25` lexical chunk retrieval alongside full-resume context to match exact tools, frameworks, and quantified metrics against job requirements.
- **Deterministic Callback Scoring:** Separates LLM rubric evaluation from Python arithmetic (`50%` Must-Haves + `30%` Experience Depth + `20%` Domain & Bonus Fit) and applies deterministic hard-blocker caps (`<60%`) when mandatory dealbreakers have zero resume evidence.
- **Conditional Coaching & Export:**
  - **Strong Fit (`>75%`):** Highlights what the employer emphasizes, how to position your experience, tailored technical/behavioral interview questions, and high-signal questions to ask the interviewer.
  - **Borderline / Low Fit (`≤75%`):** Identifies exact skill or experience gaps and surfaces transferable bridges from your existing background.
  - **Auditability & Export:** Inspect requirement-by-requirement evidence badges, raw JSON schemas, and export the complete analysis as a `.md` report.

---

## 🏗️ Project Structure

```text
job-fit-copilot/
├── data/
│   └── default_resume.md       # Canonical Markdown resume loaded by default
├── src/
│   └── jobfit/
│       ├── config.py           # Environment variables, model names, and scoring thresholds
│       ├── schemas.py          # Pydantic models (JobPostingSpec, RubricAssessment, FitReport, ResumeProfile)
│       ├── llm.py              # Structured generation client with Gemini -> Ollama failover
│       ├── ingest.py           # Multimodal JD screenshot & text extraction
│       ├── retriever.py        # Markdown chunking & BM25 lexical evidence lookup
│       ├── scorer.py           # Weighted probability math, hard-blocker caps & conditional coaching
│       └── resume_builder.py   # Resume upload parser (PDF/DOCX/Image/Text -> JSON -> Markdown)
├── streamlit_app.py            # Main Streamlit web application entrypoint
├── pyproject.toml              # Project dependencies managed via uv
├── .env                        # Local API keys and Ollama configuration (gitignored)
└── README.md                   # Project documentation
```

---

## 🚀 Getting Started

### Prerequisites
- **Python 3.11+**
- **[uv](https://docs.astral.sh/uv/)** (recommended for fast dependency management)
- A **Google Gemini API Key** (`GEMINI_API_KEY`)
- *(Optional for local fallback)* **[Ollama](https://ollama.com/)** running locally with `qwen3-vl:8b` pulled

### 1. Install Dependencies
Clone the repository and install dependencies (including PDF and DOCX parsing support for `markitdown`):

```bash
uv sync
uv add "markitdown[pdf,docx]"
```

### 2. Configure Environment Variables
Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_google_gemini_api_key_here
OLLAMA_HOST=http://localhost:11434
OLLAMA_VISION_MODEL=qwen3-vl:8b
```

*(Optional)* Pull the local vision fallback model and start Ollama:

```bash
ollama pull qwen3-vl:8b
ollama serve
```

### 3. Add Your Default Resume
Place your canonical Markdown resume at `data/default_resume.md`. Structuring sections clearly with `##` and `###` headings (such as `## Summary`, `## Work Experience`, `## Technical Skills`, `## Education`, and `## Projects`) optimizes BM25 chunk retrieval.

---

## 💻 Running the Application

Launch the Streamlit web app from the project root:

```bash
uv run streamlit run streamlit_app.py
```

### Typical Workflow
1. **Verify Active Resume:** Your `data/default_resume.md` loads automatically in the sidebar. Optionally upload a `.pdf`, `.docx`, `.md`, `.txt`, or image resume, click **Convert to Markdown**, inspect the extracted JSON, and edit the Markdown directly before scoring.
2. **Provide a Job Posting:** Upload a screenshot of a job description or paste the raw job text into the main panel.
3. **Analyze Fit:** Click **Analyze Fit & Generate Plan** to view your callback probability, sub-score breakdown, tailored interview prep or gap analysis, requirement evidence audit, and downloadable Markdown report.

---

## 📊 Scoring Rubric & Thresholds

| Dimension | Weight | What It Evaluates |
| :--- | :---: | :--- |
| **Must-Have Skills** | `50%` | Direct resume evidence for required tools, languages, and qualifications |
| **Experience Depth** | `30%` | Seniority alignment, ownership scope, and quantified impact |
| **Domain & Bonus Fit** | `20%` | Overlap with nice-to-have tools and industry context |

- **Hard-Blocker Cap:** Any unmet mandatory requirement listed under `hard_blockers` caps the final callback probability below `60%`.
- **Routing Tiers:**
  - `> 75%` → **Strong Fit** (Unlocks positioning strategy & tailored interview prep)
  - `60% – 75%` → **Borderline Fit** (Unlocks gap breakdown & transferable bridges)
  - `< 60%` → **Low Fit** (Highlights unmet hard blockers & primary gaps)