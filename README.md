<div align="center">
  <img src="banner.png" alt="ResumeInsight by Kunal Deo Banner" width="100%">

  <h1>ResumeInsight — AI-Powered ATS Resume Analyzer (V2)</h1>
  <p><strong>Created &amp; Maintained by Kunal Deo</strong></p>

  <p>
    <img src="https://img.shields.io/badge/Author-Kunal%20Deo-8b5cf6?style=for-the-badge" alt="Author: Kunal Deo"/>
    <img src="https://img.shields.io/badge/Python-3.8%2B-06b6d4?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.8+"/>
    <img src="https://img.shields.io/badge/Flask-3.0%2B-10b981?style=for-the-badge&logo=flask&logoColor=white" alt="Flask"/>
    <img src="https://img.shields.io/badge/AI-Gemini%20%2B%20Llama%203-f59e0b?style=for-the-badge" alt="Gemini + Llama 3"/>
    <img src="https://img.shields.io/badge/License-MIT-f43f5e?style=for-the-badge" alt="MIT License"/>
  </p>

  <p>
    An intelligent, full-stack Flask web application crafted by <strong>Kunal Deo</strong> that scores ATS readiness, extracts structured career entities, benchmarks resumes against target job descriptions, rewrites bullet points with AI, drafts tailored cover letters, and exports clean ATS-friendly PDFs.
  </p>
</div>

---

## ✨ Key Features

- **6-Part ATS Readiness Score (0–100)** with animated radial progress ring and detailed breakdown:
  - Contact Information (`20`)
  - Skills Section (`20`)
  - Education Section (`15`)
  - Experience Section (`15`)
  - Action Verbs & Keywords (`20`)
  - Resume Length (`10`)
- **Multi-Format & Text Resume Input**: Supports `.pdf`, `.docx`, and `.txt` (up to `5 MB`) using a resilient `pdfplumber` → `pdfminer.six` → `PyPDF2` extraction chain, **or instant direct Paste Resume Text** mode.
- **Quantified Impact & Action Verb Audit**: Detects numeric metrics (`%`, `$`/`₹`, `2x`/`10x`, scale counts), strong action verbs, quantified bullet percentage, and weak passive phrases with actionable replacement hints.
- **Live ATS Re-Score Simulator**: Edit fields or rewrite bullets inline and click **Recalculate Score** (`POST /api/rescore`) to recompute the ATS score, breakdown bars, impact audit, and Radar Chart live.
- **AI Interview Prep Studio**: Generates 6 tailored interview questions (`Technical`, `Project Deep-Dive`, `Behavioral`, `Role Alignment`) with answer strategies and category filters (`POST /api/interview-questions`).
- **Advanced PDF Link Extraction**: Captures hidden hyperlink URIs (GitHub, LinkedIn) directly from PDF document annotations.
- **Multi-Layer AI Entity & Experience Extraction**: Extracts contact info, professional summary, skills, education, work experience, projects, and certificates using **Google Gemini** with automatic **Hugging Face Llama-3** fallback and local regex/keyword heuristics.
- **Job Description (JD) Benchmarking & Keyword Gap Analysis**:
  - Match score, matched vs. missing skills, and role-specific ATS adjustment
  - Categorized keyword gaps (`Technical Skills`, `Soft Skills`, `Tools & Platforms`, `Domain Knowledge`) with projected score gain
  - Built-in sample JD quick-fill presets and live word/character counter
- **Interactive Analytics & Visualizations**:
  - Theme-aware **Chart.js Radar Chart** for category strengths
  - Readability & scannability metrics (readability score, grade, average sentence length, active voice %)
  - Industry & role detection with confidence scores
  - Formatting audit with categorized issues and strengths
- **AI Bullet Rewriting & Inline Editing**:
  - 1-click **Rewrite ✨** variations for summary, experience, and project bullets
  - Live inline **Edit** mode to refine extracted resume details directly in the dashboard
  - Real-time skill search/filter and one-click clipboard copy
- **ATS-Optimized Export & Cover Letter Studio**:
  - Generate and download a clean, single-column **ATS-Optimized PDF** (`fpdf2`)
  - Draft, copy, or download (`.txt`) a tailored **Cover Letter** powered by Gemini
  - Export complete structured analysis reports as **JSON** or print cleanly
- **Cyber-Glass UI & Live Theme Switcher**:
  - Midnight Obsidian glassmorphic dark interface with **3 live color themes** (`Obsidian Violet-Cyan`, `Cyber Emerald-Teal`, `Solar Crimson-Amber`) persisted in `localStorage`
  - Drag-and-drop file upload with instant validation and non-blocking toast notifications
- **User Accounts & History Insights**:
  - Email/password authentication and **Google OAuth** sign-in backed by **MongoDB**
  - Saved ATS score history with **Summary Stats** (Total, Average, Best, Latest Match) and a **Chart.js Score Progression** chart
- **High Performance & Caching**:
  - **Redis caching** for AI responses and **ThreadPoolExecutor** parallel processing

---

## 🛡️ Resilient AI Architecture & Performance

1. **Multi-Layer AI Fallback**: Primary requests route to **Google Gemini**. On quota limits or errors, requests gracefully fall back to **Hugging Face Llama-3** via the Hugging Face Unified API Router, and finally to deterministic local Python heuristics.
2. **Cold-Start Handling**: Exponential-backoff retry logic handles Hugging Face `503` model wake-ups automatically.
3. **Concurrent Processing**: Entity extraction, work experience parsing, and job-matching pipelines execute in parallel.
4. **Threaded Flask Server**: `threaded=True` ensures responsive concurrent request handling alongside an animated progress overlay.

---

## 📋 Requirements

- Python `3.8+`
- `pip`
- **Recommended**: `GEMINI_API_KEY` for primary AI extraction, bullet rewriting, JD review, and cover letters
- **Optional**:
  - `HF_API_KEY` for Hugging Face Llama-3 fallback
  - `MONGO_URI` for user accounts and saved analysis history
  - `GOOGLE_CLIENT_ID` & `GOOGLE_CLIENT_SECRET` for Google OAuth sign-in
  - `REDIS_URL` for caching external AI responses

---

## 🚀 Quick Setup

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment variables** (copy `.env.example` to `.env`):
   ```env
   HF_API_KEY=your_hugging_face_api_key_here
   FLASK_ENV=development
   MONGO_URI=mongodb://localhost:27017/
   MONGO_DB_NAME=resume_analyser
   GOOGLE_CLIENT_ID=
   GOOGLE_CLIENT_SECRET=
   REDIS_URL=redis://localhost:6379/0
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

3. **Run the application**:
   ```bash
   python run.py
   ```

4. **Open in browser**:
   Navigate to `http://localhost:5000`

---

## 💡 How To Use

1. Drag and drop (or browse for) a resume file (`.pdf`, `.docx`, or `.txt`, max `5 MB`).
2. Optionally paste a **Job Description** (or click a sample JD preset) to unlock JD matching, keyword gap projections, and cover letter generation.
3. Click **Analyse Resume**.
4. Explore the 4 dashboard tabs:
   - **ATS Score**: Animated radial gauge, 6-part breakdown, radar chart, and readability metrics
   - **Entity Extraction**: Industry detection, contact info, filterable skills, education, experience, projects, and certificates
   - **Job Match**: JD score, matched/missing skills, role-specific ATS adjustment, keyword gap projection, and AI Cover Letter generator
   - **Feedback & Tips**: Formatting issues and detected resume strengths
5. **Optimize & Export**: Click **Rewrite ✨** on bullets, toggle **Edit** to tweak content inline, **Download ATS PDF**, or **Export JSON**.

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

## 📁 Project Structure

```text
.
├── run.py                           # Flask entry point (threaded=True)
├── requirements.txt                 # Python dependencies
├── .env.example                     # Environment variable template
├── vercel.json                      # Vercel deployment configuration
├── LICENSE                          # MIT License (Copyright © 2026 Kunal Deo)
└── app/
    ├── __init__.py                  # App factory, OAuth & DB initialization
    ├── models/
    │   ├── __init__.py
    │   └── db.py                    # MongoDB user & analysis persistence
    ├── routes/
    │   ├── __init__.py
    │   ├── auth.py                  # Google OAuth routes
    │   └── main.py                  # Analysis, PDF export, bullet rewrite & cover letter APIs
    ├── services/
    │   ├── __init__.py
    │   ├── hf_client.py             # Gemini + HF Llama-3 client & fallback heuristics
    │   ├── parser.py                # PDF / DOCX / TXT parsing + hyperlink extraction
    │   ├── ats_scorer.py            # 6-part ATS scoring engine
    │   ├── matcher.py               # Resume-to-JD matching
    │   ├── experience_extractor.py  # Work & education extraction
    │   ├── formatting_scorer.py     # Formatting audit
    │   ├── readability_scorer.py    # Readability & active voice scorer
    │   ├── industry_detector.py     # Industry classification
    │   ├── keyword_gap.py           # Categorized keyword gaps & score projection
    │   ├── role_ats_scorer.py       # Role-specific ATS adjustment
    │   ├── section_feedback.py      # Per-section actionable feedback
    │   ├── jd_review.py             # Job description review generator
    │   ├── bullet_rewriter.py       # AI bullet variation generator
    │   ├── cover_letter.py          # AI tailored cover letter generator
    │   ├── impact_analyzer.py       # Quantified metrics & weak-phrase auditor
    │   ├── interview_prep.py        # AI interview question generator
    │   └── pdf_generator.py         # Single-column ATS PDF generator
    ├── templates/
    │   ├── base.html                # Layout, theme switcher, toast & loading overlay
    │   ├── index.html               # Hero, drag-and-drop upload & JD presets
    │   ├── result.html              # Multi-tab analytics dashboard
    │   ├── history.html             # Saved ATS analysis history
    │   ├── signin.html              # Sign in page
    │   └── signup.html              # Create account page
    ├── static/
    │   ├── css/style.css            # Cyber-Glass theme system & responsive styles
    │   └── favicon.png
    └── utils/
        ├── __init__.py
        ├── cache.py                 # Redis caching helpers
        └── helpers.py               # File validation & skill/keyword cleanup
└── tests/
    └── test_core.py                 # Unit tests for ATS, impact, interview & formatting services
```

---

## 🔌 API & Web Endpoints

- `GET /` — Home page with drag-and-drop resume uploader and JD presets
- `GET /signup` / `POST /signup` — Create account
- `GET /signin` / `POST /signin` — Sign in
- `GET /auth/login/google` — Sign in with Google
- `GET /auth/callback` — Google OAuth callback
- `GET /logout` — End user session
- `GET /history` — View saved ATS score history (requires sign in)
- `POST /analyse` — Analyze resume (`resume` file + optional `job_description` text)
- `POST /api/rewrite-bullet` — Generate AI variations for a resume bullet
- `POST /api/rescore` — Recalculate ATS score and breakdown live from edited resume data
- `POST /api/interview-questions` — Generate tailored interview questions and prep strategies
- `POST /api/download-ats-pdf` — Generate and download a clean ATS-friendly PDF
- `POST /api/generate-cover-letter` — Generate a tailored cover letter

---

## 🧪 Running Tests

```bash
python3 -m unittest discover -s tests -v
```

---

## 🚢 Deployment Notes

- Runs with `threaded=True` for concurrent request handling.
- Compatible with Vercel (`vercel.json`), Render, Heroku, and standard WSGI servers (`gunicorn`).
- Configure **MongoDB Atlas** (`MONGO_URI`) and **Upstash / Redis** (`REDIS_URL`) for production cloud deployments.

---

## 📄 License

Distributed under the MIT License. Copyright © 2026 **Kunal Deo**. See [LICENSE](LICENSE) for details.

---

<div align="center">
  <strong>Built with ❤️ by Kunal Deo</strong>
</div>
