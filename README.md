<div align="center">
  <h1>AI-Powered Resume &amp; ATS Analyzer (ResumeInsight)</h1>
  <p><strong>Created &amp; Maintained by <a href="https://github.com/kunaldeo001">Kunal Deo</a></strong></p>

  <p>
    <a href="https://github.com/kunaldeo001">
      <img src="https://img.shields.io/badge/Author-Kunal%20Deo-8b5cf6?style=for-the-badge&logo=github&logoColor=white" alt="Author: Kunal Deo"/>
    </a>
    <img src="https://img.shields.io/badge/Python-3.8%2B-06b6d4?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.8+"/>
    <img src="https://img.shields.io/badge/Flask-3.0%2B-10b981?style=for-the-badge&logo=flask&logoColor=white" alt="Flask"/>
    <img src="https://img.shields.io/badge/AI-Gemini%20%2B%20Llama%203-f59e0b?style=for-the-badge" alt="Gemini + Llama 3"/>
    <a href="LICENSE">
      <img src="https://img.shields.io/badge/License-MIT-f43f5e?style=for-the-badge" alt="MIT License"/>
    </a>
  </p>

  <p>
    A full-stack, AI-powered Flask web application crafted by <a href="https://github.com/kunaldeo001"><strong>Kunal Deo</strong></a> that evaluates ATS readiness, audits quantified resume impact, benchmarks resumes against job descriptions, generates tailored interview questions, rewrites bullet points with AI, drafts personalized cover letters, and exports clean ATS-friendly PDFs.
  </p>

  <p>
    <a href="#-key-features">Features</a> •
    <a href="#-ats-scoring-breakdown">Scoring</a> •
    <a href="#-architecture-overview">Architecture</a> •
    <a href="#-quick-setup">Setup</a> •
    <a href="#-api--web-endpoints">API</a> •
    <a href="#-running-tests">Tests</a>
  </p>
</div>

---

## ✨ Key Features

- **6-Part ATS Readiness Score (`0–100`)**: Animated conic progress ring, Radar Chart, and detailed category breakdown.
- **Dual Input Mode (File Upload + Paste Text)**: Drag-and-drop `.pdf`, `.docx`, or `.txt` files (up to `5 MB`) via a resilient `pdfplumber` → `pdfminer.six` → `PyPDF2` extraction chain, or switch to **Paste Text** (with a 1-click **Load Sample Resume** preset) for instant analysis without a file.
- **Quantified Impact & Action Verb Audit**: Measures numeric metrics (`%`, currency values, `2x`/`10x` multipliers, scale numbers), strong action verbs, repeated bullet-opener verbs, quantified bullet ratio, and weak passive phrases with actionable upgrades.
- **Skill Domain Taxonomy & Career Breadth**: Automatically groups skills into domains (`Languages`, `Frontend & UI`, `Backend & APIs`, `Databases & Caching`, `Cloud & DevOps`, `AI / ML & Data`, `Tools & Testing`) with a stack breadth score.
- **Live ATS Re-Score & Version Comparison**: Edit details or apply AI rewrites inline, click **Recalculate Score** (`POST /api/rescore`), and view a **Before vs. After Edit Comparison** (`POST /api/compare-resumes`) showing exact ATS and Impact deltas live.
- **AI Interview Prep Studio**: Generates 6 customized interview questions across **Technical**, **Project Deep-Dive**, **Behavioral**, and **Role Alignment** categories with answer strategies and live category filtering.
- **Job Description Benchmarking & Keyword Gap Analysis**:
  - Match score, target seniority detection, matched vs. missing skills (click missing skills to add them in 1 click), and role-specific ATS adjustment
  - Categorized keyword gaps (`Technical Skills`, `Soft Skills`, `Tools & Platforms`, `Domain Knowledge`) with projected score gains
  - Quick-fill sample JD presets and live word/character counters
- **AI Bullet Rewriter & Tailored Cover Letter Studio**:
  - 1-click **Rewrite ✨** STAR-method variations for experience, project, and summary bullets
  - Gemini-powered tailored cover letter generator with word/char counter, copy to clipboard, and `.txt` export
- **ATS PDF, Markdown & Structured Report Export**:
  - Stream and download a clean single-column **ATS-Optimized PDF** (`fpdf2`) with zero temporary file leaks
  - Export your edited resume as clean **Markdown (`.md`)** (`POST /api/export-markdown`), **JSON**, or print cleanly
- **Interactive Analytics & Readability**:
  - Theme-aware **Chart.js Radar Chart** for category strengths, **Est. Scan Time** (`~Xs`), readability score, average sentence length, and active voice ratio
- **Cyber-Glass UI & Live Theme Switcher**:
  - Midnight Obsidian glassmorphic dark UI with **3 live color themes** (`Obsidian Violet-Cyan`, `Cyber Emerald-Teal`, `Solar Crimson-Amber`) persisted in `localStorage`
  - Non-blocking toast notifications, interactive skill search/filter, add/remove skill pills, and animated progress overlay
- **Priority Action Roadmap**: Interactive fix checklist on the results page ranking high-impact resume improvements by estimated point gain (`High`, `Medium`, `Quick Win`).
- **User Accounts & History Insights**:
  - Email/password authentication (with password visibility toggle & match validation) and **Google OAuth** backed by **MongoDB**
  - Saved ATS history with summary KPI cards, a **Chart.js Score Progression** chart, filename search, band filter, row deletion, and **CSV Export**

---

## 📊 ATS Scoring Breakdown

| Category | Max Points | What Is Evaluated |
| :--- | :---: | :--- |
| **Contact Information** | `20` | Full name, valid email address, and phone number |
| **Skills Section** | `20` | Dedicated skills header and recognized technical/domain skills |
| **Education Section** | `15` | Education header, degree keywords, and institution markers |
| **Work Experience** | `15` | Experience section presence and extracted role/company entries |
| **Action Verbs & Keywords** | `20` | Strong action verbs and high-signal domain terminology |
| **Resume Length** | `10` | Optimal word count (`300–800` words) for ATS scannability |
| **Total** | **`100`** | **Composite ATS Readiness Score** |

---

## 🛡️ Resilient AI Architecture & Performance

1. **Multi-Layer AI Fallback**: Primary requests route to **Google Gemini**. On quota limits or errors, requests automatically fall back to **Hugging Face Llama-3** via the Unified API Router, and finally to deterministic local Python heuristics.
2. **Cold-Start Handling**: Exponential-backoff retry logic handles Hugging Face `503` model wake-ups gracefully.
3. **Parallel Processing**: Entity extraction, work experience parsing, and job-matching tasks run concurrently via `ThreadPoolExecutor`.
4. **Redis Response Caching**: Caches external AI API outputs for near-instant repeat analyses.

---

## 🏗️ Architecture Overview

```mermaid
graph TD
    A([User / Browser]) <--> B[Frontend - HTML / Cyber-Glass CSS / Chart.js]
    B <--> C[Backend - Flask Web Server]

    C -->|User & History Data| D[(MongoDB)]
    C -->|AI Response Caching| E[(Redis)]

    C <-->|Primary AI Engine| G[Google Gemini API]
    C <-.->|Fallback AI Engine| F[Hugging Face API]
    C <-->|Authentication| H[Google OAuth]
```

---

## 🚀 Quick Setup

### Prerequisites
- Python `3.8+` and `pip`

### 1. Clone the repository
```bash
git clone https://github.com/kunaldeo001/AI-powered-Resume-ATS-Analyzer.git
cd AI-powered-Resume-ATS-Analyzer
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure environment variables
Copy `.env.example` to `.env` and fill in the keys you need:

| Variable | Required | Purpose |
| :--- | :---: | :--- |
| `GEMINI_API_KEY` | Recommended | Primary AI engine (entity extraction, bullet rewriting, JD review, cover letters, interview prep) |
| `HF_API_KEY` | Optional | Hugging Face Llama-3 fallback when Gemini is unavailable or rate-limited |
| `MONGO_URI` | Optional | MongoDB connection string for user accounts and saved analysis history |
| `MONGO_DB_NAME` | Optional | Database name (default: `resume_analyser`) |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | Optional | Enables **Continue with Google** OAuth sign-in |
| `REDIS_URL` | Optional | Redis connection string for caching AI responses |
| `FLASK_ENV` | Optional | Set to `development` for local debugging |

### 4. Run the application
```bash
python run.py
```
Open **`http://localhost:5000`** in your browser.

---

## 💡 How To Use

1. **Provide Your Resume**: Drag and drop a `.pdf`, `.docx`, or `.txt` file (`max 5 MB`), or click **Paste Text** to paste resume content directly.
2. **Target a Role (Optional)**: Paste a **Job Description** or click a sample JD preset (`Full-Stack SWE`, `AI / ML Engineer`) to unlock JD matching, keyword gap projections, and tailored cover letters.
3. **Click `Analyse Resume`** and explore the **5 dashboard tabs**:
   - **ATS Score**: Conic score gauge, 6-part breakdown, Radar Chart, readability metrics, and **Impact & Metrics Audit**
   - **Entity Extraction**: Detected industry, contact details, filterable skills, education, experience, projects, and certificates
   - **Job Match**: JD score, matched/missing skills, role-specific ATS adjustment, keyword gap projection, and **Tailored Cover Letter Studio**
   - **Interview Prep ✨**: Generate and filter 6 personalized interview questions with answer strategies
   - **Feedback & Tips**: Formatting issues and detected resume strengths
4. **Optimize & Export**: Rewrite bullets with **Rewrite ✨**, toggle **Edit** to update fields inline, click **Recalculate Score** to verify improvements live, and export via **Download ATS PDF**, **Export JSON**, or **Print**.

---

## 📁 Project Structure

```text
.
├── run.py                           # Flask entry point (threaded=True)
├── requirements.txt                 # Python dependencies
├── .env.example                     # Environment variable template
├── vercel.json                      # Vercel deployment configuration
├── LICENSE                          # MIT License (Copyright © 2026 Kunal Deo)
├── app/
│   ├── __init__.py                  # App factory, OAuth & DB initialization
│   ├── models/
│   │   ├── __init__.py
│   │   └── db.py                    # MongoDB user & analysis persistence
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py                  # Google OAuth routes
│   │   └── main.py                  # Web routes, /analyse, /api/rescore & AI endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   ├── hf_client.py             # Gemini + HF Llama-3 client & fallback heuristics
│   │   ├── parser.py                # PDF / DOCX / TXT parsing + hyperlink extraction
│   │   ├── ats_scorer.py            # 6-part ATS scoring engine
│   │   ├── impact_analyzer.py       # Quantified metrics, repeated-verb & weak-phrase auditor
│   │   ├── interview_prep.py        # AI interview question generator
│   │   ├── skill_taxonomy.py        # Domain-based skill categorization & breadth scoring
│   │   ├── resume_comparator.py     # Before/after version comparison engine
│   │   ├── roadmap_generator.py     # Ranked Priority Fix Roadmap generator
│   │   ├── matcher.py               # Resume-to-JD matching
│   │   ├── experience_extractor.py  # Work & education extraction
│   │   ├── formatting_scorer.py     # Formatting audit
│   │   ├── readability_scorer.py    # Readability & active voice scorer
│   │   ├── industry_detector.py     # Industry classification
│   │   ├── keyword_gap.py           # Categorized keyword gaps & score projection
│   │   ├── role_ats_scorer.py       # Role-specific ATS adjustment
│   │   ├── section_feedback.py      # Per-section actionable feedback
│   │   ├── jd_review.py             # Job description review generator
│   │   ├── bullet_rewriter.py       # JD-aware AI bullet variation generator
│   │   ├── cover_letter.py          # AI tailored cover letter generator
│   │   ├── markdown_exporter.py     # Clean Markdown resume exporter
│   │   └── pdf_generator.py         # Single-column ATS PDF generator (in-memory & file)
│   ├── templates/
│   │   ├── base.html                # Layout, live theme switcher, toast & loading overlay
│   │   ├── index.html               # Hero, file/text toggle, drag-and-drop & JD presets
│   │   ├── result.html              # 5-tab analytics, rescore & interview studio
│   │   ├── history.html             # Saved ATS history with KPI cards & trend chart
│   │   ├── signin.html              # Sign in page
│   │   └── signup.html              # Create account page
│   ├── static/
│   │   ├── css/style.css            # Cyber-Glass theme system & responsive styles
│   │   └── favicon.png
│   └── utils/
│       ├── __init__.py
│       ├── cache.py                 # SHA-256 Redis + in-memory TTL cache helpers
│       └── helpers.py               # File validation & skill/keyword cleanup
└── tests/
    └── test_core.py                 # Unit tests for ATS, impact, interview & formatting services
```

---

## 🔌 API & Web Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Home page with file upload, paste-text mode, and JD presets |
| `GET` | `/health` | Service health check (DB, Gemini, and Hugging Face status) |
| `GET` / `POST` | `/signup` | User registration |
| `GET` / `POST` | `/signin` | User sign-in |
| `GET` | `/auth/login/google` | Google OAuth login redirect |
| `GET` | `/auth/callback` | Google OAuth callback handler |
| `GET` | `/logout` | Clear session and log out |
| `GET` | `/history` | Saved ATS score history, summary KPIs, and progression chart |
| `POST` | `/api/history/<analysis_id>/delete` | Delete a saved analysis record owned by the signed-in user |
| `POST` | `/analyse` | Analyze uploaded resume (`resume`) or pasted text (`resume_text`) with optional `job_description` |
| `POST` | `/api/analyse-json` | Headless JSON endpoint returning ATS, impact, readability, taxonomy & roadmap |
| `POST` | `/api/rewrite-bullet` | Generate 3 STAR-method AI variations for a bullet or summary |
| `POST` | `/api/rescore` | Recalculate ATS score, breakdown, and impact metrics from edited JSON |
| `POST` | `/api/compare-resumes` | Compare baseline vs. updated resume snapshots and compute score deltas |
| `POST` | `/api/interview-questions` | Generate 6 tailored interview questions and strategies |
| `POST` | `/api/download-ats-pdf` | Build and stream a single-column ATS-optimized PDF |
| `POST` | `/api/export-markdown` | Export edited resume profile as a formatted `.md` file |
| `POST` | `/api/generate-cover-letter` | Draft a tailored cover letter from resume profile and JD |

---

## 🧪 Running Tests

```bash
python3 -m unittest discover -s tests -v
```

---

## 🚢 Deployment Notes

- Runs with `threaded=True` for concurrent request handling.
- Compatible with **Vercel** (`vercel.json`), **Render**, **Heroku**, and standard WSGI servers (`gunicorn`).
- Configure **MongoDB Atlas** (`MONGO_URI`) and **Upstash / Redis** (`REDIS_URL`) for production deployments.

---

## 📄 License

Distributed under the MIT License. Copyright © 2026 **Kunal Deo**. See [LICENSE](LICENSE) for details.

---

<div align="center">
  <strong>Built with ❤️ by <a href="https://github.com/kunaldeo001">Kunal Deo</a></strong>
</div>
