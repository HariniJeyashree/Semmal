---
title: Semmal Career Mentor
emoji: 🚀
colorFrom: blue
colorTo: purple
sdk: docker
pinned: false
---
# Semmal (செம்மல்): Multi-Agent Skill-Gap Analysis & Career Preparation Copilot

An enterprise-grade multi-agent career preparation workstation that helps candidates analyze job descriptions, semantically identify their skill gaps against requirements, audit evaluation reasoning for bias, and generate customized technical and behavioral interview preparation guides.

---

## 📋 Project Development & Journey

### Project Background & Motivation
Modern job preparation is fragmented. Candidates and students struggle to understand their specific skill gaps when targeting roles. Traditional automated screening systems (ATS) rely on rigid keyword matching, filtering out qualified candidates who lack specific phrasing. Additionally, manual evaluation of resume alignment is slow and subjective, leaving candidates without constructive feedback.

**My Machine Learning Journey & Why I Built This:**
The resume and Job Description (JD) keyword matching ML model integrated into Semmal marks the very beginning of my Machine Learning journey. When I started, I used a simple Logistic Regression model. Driven by curiosity, I then experimented with Random Forest and eventually had the idea of putting multiple models (Logistic Regression, Random Forest, Gradient Boosting) into a "race" to see which performed best. 

I also encountered class imbalance issues early on. At first, I learned basic oversampling techniques, and my knowledge has since grown to encompass advanced techniques like MLSMOTE, SMOTE, and KNN imputation to create synthetic datasets for minority classes. 

I integrated this early ML keyword-matching model into Semmal to reflect my learning growth and provide a rock-solid, deterministic foundation for the application. Our overarching motivation is to help candidates and students understand exactly where they stand relative to real-world job requirements, identify their technical and behavioral skill gaps, and provide them with personalized, AI-driven interview preparation plans to target their desired job roles.

### Technical Roadblocks & Challenges Faced
During the development and scaling of the multi-agent system, we encountered several advanced architectural challenges:
* **API Rate Limiting & Concurrency Exhaustion (429 Errors):** When running batch evaluations for multiple resumes concurrently, sequential API calls easily exceeded the provider's RPM (Requests Per Minute) limits, resulting in `429 Too Many Requests` API exceptions and failed evaluations.
* **Schema Validation & Unstructured LLM Outputs:** Models would occasionally return markdown-wrapped JSON code blocks (e.g. ````json ... ````) or omit required parameters, causing JSON parser failures and application crashes when saving data to PostgreSQL.
* **Context-Collided Search Query Hallucinations (e.g. Music Video Recommendations):** In the resource-recommendation phase, querying public search engines using raw, LLM-generated keywords returned highly irrelevant results. For instance, searching for the technical skill `"DAX"` (Data Analysis Expressions for Power BI) yielded music videos by the rap artist *Dax* rather than technical tutorials.
* **Transient Database Connections & Concurrency Collisions:** Concurrently committing evaluation scores and generated interview questions for multiple sessions to our cloud Neon PostgreSQL database frequently caused connection timeouts and transaction collisions.
* **Vector Isolation & Context Leakage:** Ingesting multiple resumes into a global ChromaDB instance threatened cross-user context leakage, where search queries for one job session could retrieve matches from previous candidates' sessions.

---

### Engineering Solutions & Security Actions
To address these technical roadblocks and deliver a secure, production-grade application, we implemented the following strategies:
* **Resilient API Retries & Fallbacks:** Designed a custom wrapper with exponential backoff and retry decorators to gracefully handle `429` rate limits. If primary model services fail, the system automatically redirects requests to secondary fallback LLM providers.
* **Strict Structured Outputs via Pydantic:** Leveraged native structured completions utilizing strict Pydantic model definitions. This forces the LLM to output valid, parsed JSON matching our database schemas, throwing safe validation exceptions and default backups rather than runtime crashes.
* **Decoupled Targeted Search with Domain-Scoped Operators:** Decoupled the resource lookup process entirely from the LLM context. The LLM is restricted strictly to identifying the missing skill names. The backend then programmatically queries the search engine using quoted terms and strict domain scoping (e.g., `"{skill}" tutorial site:freecodecamp.org OR site:developer.mozilla.org OR site:youtube.com`), successfully filtering out irrelevant musical or commercial search results.
* **Database Session Retry & Rollback Wrappers:** Wrapped our SQLAlchemy/SQLModel commits in retry logic. If a connection fails or encounters a transient deadlock, the transaction is rolled back and re-attempted, ensuring transaction integrity.
* **Dynamic Collection Isolation:** Implemented session-scoped ChromaDB collection instantiation. Each user session generates an isolated collection mapped to the specific `job_session_id`, ensuring resume data is segregated and context leakage is prevented.
* **Authentication Safeguards:** Stored JWT refresh tokens in `HttpOnly` and `SameSite` cookies to protect against XSS, and integrated `slowapi` rate limiting on login/register endpoints to mitigate brute-force vectors.

---

### Project Deliverables & Outcomes
The final result is a responsive, highly secure web application containing a complete candidate career preparation workstation. 

#### 🛠️ Tech Stack
* **Frontend:** Next.js 14, React, Tailwind CSS, Framer Motion, Lucide Icons.
* **Backend:** Python FastAPI (**19 REST endpoints** including `/health` and `/api/v1/metrics`), Google Gemini GenAI SDK + Groq fallback, Pydantic (Structured Outputs).
* **Data & Storage:** ChromaDB (session-scoped Vector retrieval), Neon PostgreSQL (via SQLModel) for persistent storage of AI sessions, SQLite (local backup).
* **Security & Infrastructure:** Slowapi (Rate Limiting), Bcrypt (Secure Password Hashing), PyPDF (Server-side PDF Extraction), Docker Compose.

#### 📊 Verified Benchmarks & Automated Tests
* **Automated Pytest Suite (`backend/tests/test_semmal_eval.py`)**: **7 / 7 passing** — covers all endpoints, multi-user session isolation (`403`/`404` + zero ChromaDB cross-session leakage), 429 exponential-backoff retries + Groq fallback, and Resume Optimizer self-correction retries.
* **RAG Retrieval Evaluation (`15` queries × `15` candidate profiles)**: **Recall@1 = `0.9333`**, **Recall@3 = `1.0000`**, **MRR@3 = `0.9667`**, **Avg Retrieval Latency = `1.53 ms`**.
* **ML Keyword Scorer (`backend/models/eval_report.json`)**: **Gradient Boosting (`94.2%` accuracy, `0.944` F1)** vs. Random Forest (`80.9%` acc, `0.778` F1) and Logistic Regression (`57.9%` acc, `0.559` F1) over **13,896** ESCO skills.

---

## 🚀 Quick Start

### 1. Backend Setup
```bash
cd backend
python -m venv .venv
# On Windows:
.\.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
python verify_setup.py
uvicorn main:app --reload
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Visit [http://localhost:3000](http://localhost:3000) to view the animated dashboard.
