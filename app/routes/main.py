from flask import (
    Blueprint, render_template, request, session, redirect, url_for, jsonify, send_file
)
import io
import os
import tempfile
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from concurrent.futures import ThreadPoolExecutor

from app.services.parser import extract_text
from app.services.hf_client import extract_entities, extract_name_fallback
from app.services.ats_scorer import calculate_ats_score
from app.services.matcher import match_resume_to_job
from app.services.jd_review import generate_jd_review
from app.services.experience_extractor import (
    extract_work_experience, extract_education
)
from app.services.formatting_scorer import score_formatting
from app.services.readability_scorer import score_readability
from app.services.industry_detector import detect_industry
from app.services.section_feedback import generate_section_feedback
from app.services.keyword_gap import categorise_keyword_gaps
from app.services.role_ats_scorer import score_role_specific_ats
from app.services.bullet_rewriter import rewrite_bullet
from app.services.cover_letter import generate_cover_letter
from app.services.pdf_generator import generate_ats_pdf_bytes
from app.services.markdown_exporter import format_resume_markdown
from app.services.impact_analyzer import analyze_impact
from app.services.interview_prep import generate_interview_questions
from app.services.skill_taxonomy import categorize_skills
from app.services.resume_comparator import compare_resume_versions
from app.services.roadmap_generator import generate_priority_roadmap
from app.services.ats_scorer import ATS_MAX_POINTS
from app.utils.helpers import extract_skills_from_keywords, clean_keywords
from app.models.db import (
    create_user,
    get_user_by_email,
    save_analysis,
    get_user_analyses,
    delete_user_analysis,
    is_db_available,
)

main_bp = Blueprint("main", __name__)

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}
MAX_FILE_BYTES = 5 * 1024 * 1024  # 5MB


def _score_band_and_class(score: int) -> tuple[str, str]:
    if score >= 80:
        return "Excellent", "excellent"
    if score >= 60:
        return "Good", "good"
    if score >= 40:
        return "Needs Work", "fair"
    return "Poor", "poor"


def _humanize_breakdown(breakdown: dict) -> dict:
    breakdown_labels = {
        "contact_info": "Contact Information",
        "contact": "Contact Information",
        "skills_section": "Skills",
        "skills": "Skills",
        "education_section": "Education",
        "education": "Education",
        "experience_section": "Work Experience",
        "experience": "Work Experience",
        "action_verbs": "Action Verbs & Keywords",
        "keywords": "Action Verbs & Keywords",
        "action_keywords": "Action Verbs & Keywords",
        "action_verbs_keywords": "Action Verbs & Keywords",
        "length": "Resume Length",
        "resume_length": "Resume Length",
    }
    breakdown_display = {}
    for k, v in breakdown.items():
        label = breakdown_labels.get(k.lower(), k.replace("_", " ").title())
        total_possible = ATS_MAX_POINTS.get(k.lower(), 20)
        breakdown_display[label] = {
            "earned": v,
            "total": total_possible,
        }
    return breakdown_display


def _reconstruct_resume_text(data: dict) -> str:
    """Reconstruct plain resume text from edited dashboard JSON for live rescoring."""
    parts = []
    for key in ("name", "email", "phone", "linkedin", "github"):
        val = str(data.get(key, "") or "").strip()
        if val and val.lower() != "not detected":
            parts.append(val)

    summary = str(data.get("summary", "") or "").strip()
    if summary:
        parts.extend(["Summary", summary])

    skills = data.get("skills") or []
    if skills:
        parts.extend(["Technical Skills", ", ".join(str(s) for s in skills if s)])

    experience = data.get("experience") or []
    if experience:
        parts.append("Work Experience")
        for exp in experience:
            if not isinstance(exp, dict):
                continue
            header = " ".join(
                str(exp.get(k, "") or "").strip()
                for k in ("title", "company", "duration")
                if exp.get(k)
            )
            if header:
                parts.append(header)
            desc = exp.get("description") or []
            if isinstance(desc, str):
                parts.append(f"- {desc}")
            elif isinstance(desc, list):
                for b in desc:
                    if str(b).strip():
                        parts.append(f"- {str(b).strip()}")

    projects = data.get("projects") or []
    if projects:
        parts.append("Projects")
        for proj in projects:
            if not isinstance(proj, dict):
                continue
            if proj.get("title"):
                parts.append(str(proj["title"]).strip())
            desc = proj.get("description") or []
            if isinstance(desc, str):
                parts.append(f"- {desc}")
            elif isinstance(desc, list):
                for b in desc:
                    if str(b).strip():
                        parts.append(f"- {str(b).strip()}")

    education = data.get("education") or []
    if education:
        parts.append("Education")
        for edu in education:
            if not isinstance(edu, dict):
                continue
            line = " ".join(
                str(edu.get(k, "") or "").strip()
                for k in ("degree", "institution", "location", "year")
                if edu.get(k)
            )
            if line:
                parts.append(line)

    return "\n".join(parts)


def allowed_file(filename: str) -> bool:
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


@main_bp.route("/")
def index():
    return render_template("index.html")


@main_bp.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "db_available": is_db_available(),
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY")),
        "hf_configured": bool(os.getenv("HF_API_KEY")),
    })


@main_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "GET":
        return render_template("signup.html")

    if not is_db_available():
        return render_template(
            "signup.html",
            error="Database is not configured. Set MONGO_URI first.",
        )

    full_name = request.form.get("fullname", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not full_name or not email or not password:
        return render_template("signup.html", error="All fields are required.")

    if len(password) < 4:
        return render_template(
            "signup.html",
            error="Password must be at least 4 characters long.",
        )

    if password != confirm_password:
        return render_template("signup.html", error="Passwords do not match.")

    user_doc, create_error = create_user(
        full_name=full_name,
        email=email,
        password_hash=generate_password_hash(password),
    )
    if create_error:
        return render_template("signup.html", error=create_error)

    session["user_id"] = str(user_doc["_id"])
    session["user_name"] = user_doc.get("full_name", "")
    session["user_email"] = user_doc.get("email", "")
    return redirect(url_for("main.index"))


@main_bp.route("/signin", methods=["GET", "POST"])
def signin():
    if request.method == "GET":
        return render_template("signin.html", error=request.args.get("error"))

    if not is_db_available():
        return render_template(
            "signin.html",
            error="Database is not configured. Set MONGO_URI first.",
        )

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not email or not password:
        return render_template("signin.html", error="Email and password are required.")

    user_doc = get_user_by_email(email)
    if not user_doc:
        return render_template("signin.html", error="No account found for this email.")

    if not check_password_hash(user_doc.get("password_hash", ""), password):
        return render_template("signin.html", error="Incorrect password.")

    session["user_id"] = str(user_doc["_id"])
    session["user_name"] = user_doc.get("full_name", "")
    session["user_email"] = user_doc.get("email", "")
    return redirect(url_for("main.index"))


@main_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("main.index"))


@main_bp.route("/history")
def history():
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("main.signin"))

    analyses = get_user_analyses(user_id=user_id, limit=30)
    scores = [a.get("score", 0) for a in analyses if isinstance(a.get("score"), (int, float))]
    matches = [a.get("match_score") for a in analyses if isinstance(a.get("match_score"), (int, float))]
    history_stats = {
        "total": len(analyses),
        "avg_score": round(sum(scores) / len(scores)) if scores else 0,
        "best_score": max(scores) if scores else 0,
        "latest_match": matches[0] if matches else None,
    }
    return render_template("history.html", analyses=analyses, history_stats=history_stats)


@main_bp.route("/api/history/<analysis_id>/delete", methods=["POST"])
def api_delete_history(analysis_id: str):
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"error": "Authentication required"}), 401
    if not is_db_available():
        return jsonify({"error": "Database is not configured"}), 503

    deleted = delete_user_analysis(user_id=user_id, analysis_id=analysis_id)
    if not deleted:
        return jsonify({"error": "Analysis record not found"}), 404
    return jsonify({"deleted": True, "id": analysis_id})


@main_bp.route("/analyse", methods=["POST"])
def analyse():
    file = request.files.get("resume")
    pasted_text = request.form.get("resume_text", "").strip()
    job_description = request.form.get("job_description", "").strip()

    tmp_path = None
    filename_safe = "Pasted_Resume.txt"

    if file and file.filename:
        if not allowed_file(file.filename):
            return render_template(
                "index.html",
                error="Unsupported file type. Upload a PDF, DOCX, or TXT."
            )

        file_bytes = file.read()
        if len(file_bytes) > MAX_FILE_BYTES:
            return render_template("index.html",
                                   error="File exceeds 5MB limit.")

        filename_safe = secure_filename(file.filename)
        suffix = "." + filename_safe.rsplit(".", 1)[1].lower()
        tmp = tempfile.NamedTemporaryFile(
            delete=False, suffix=suffix
        )
        tmp.write(file_bytes)
        tmp.flush()
        tmp.close()
        tmp_path = tmp.name
    elif not pasted_text:
        return render_template("index.html",
                               error="Please upload a resume file or paste your resume text.")

    try:
        if tmp_path:
            # Parse text (uses pdfplumber->pdfminer->PyPDF2 chain)
            resume_text = extract_text(tmp_path)
        else:
            resume_text = pasted_text

        if not resume_text or len(resume_text.strip()) < 50:
            return render_template(
                "index.html",
                error=(
                    "Could not extract enough readable text (minimum 50 characters). "
                    "Try saving as a different format or pasting fuller resume text."
                )
            )

        # Step 2 + 3: Run entity extraction and experience extraction in parallel
        # extract_entities hits Gemini/HF API (slow)
        # extract_education is regex-based (fast) and included in experience extraction
        # Running together saves ~2-3 seconds
        entities_result = None
        work_experience = None
        
        executor = ThreadPoolExecutor(max_workers=2)
        entities_future = executor.submit(extract_entities, resume_text)
        experience_future = executor.submit(extract_work_experience, resume_text)
        
        try:
            entities_result = entities_future.result(timeout=90)
        except Exception as e:
            print(f"[Analyse] Entity extraction failed: {e}")
            entities_result = {"name": None, "email": "", "phone": "", "skills": []}
        
        try:
            work_experience = experience_future.result(timeout=30)
        except Exception as e:
            print(f"[Analyse] Experience extraction failed: {e}")
            work_experience = []
            
        executor.shutdown(wait=False)
        
        name = entities_result.get("name")
        if not name or str(name).strip().lower() == "not detected":
            name = extract_name_fallback(resume_text)
        email = entities_result.get("email", "")
        phone = entities_result.get("phone", "")
        summary = entities_result.get("summary", "")
        
        import re
        github_match = re.search(r'(https?://(?:www\.)?github\.com/[A-Za-z0-9_-]+)', resume_text, re.IGNORECASE)
        github = github_match.group(1) if github_match else ""

        linkedin_match = re.search(r'(https?://(?:www\.|[a-z]{2}\.)?linkedin\.com/in/[A-Za-z0-9_-]+)', resume_text, re.IGNORECASE)
        linkedin = linkedin_match.group(1) if linkedin_match else ""

        raw_keywords = entities_result.get("skills", [])

        # Skills and keyword cleanup
        extracted_skills = extract_skills_from_keywords(raw_keywords)
        extracted_keywords = clean_keywords(raw_keywords)

        # Experience extraction fallback
        extracted_experience = entities_result.get("experience")
        if extracted_experience is not None and isinstance(extracted_experience, list):
            work_experience = extracted_experience

        # Education extraction
        extracted_education = entities_result.get("education", [])
        if extracted_education and isinstance(extracted_education[0], dict):
            education = extracted_education
        else:
            education = extract_education(resume_text)

        # Certificates & Projects extraction
        certificates = entities_result.get("certificates", [])
        projects = entities_result.get("projects", [])

        # ATS scoring (6 sections, total 100)
        ats_entities = {
            "name": name,
            "email": email,
            "phone": phone,
            "skills": extracted_skills,
            "experience": work_experience,
            "education": education,
        }
        ats_result = calculate_ats_score(resume_text, entities=ats_entities)
        score = ats_result.get("score", 0)
        breakdown = ats_result.get("breakdown", {})
        suggestions = ats_result.get("suggestions", [])

        # Job match analysis
        job_match = None
        job_review = None
        if job_description:
            job_match = match_resume_to_job(
                resume_text, job_description
            )
            job_review = generate_jd_review(
                resume_text=resume_text,
                job_description=job_description,
                job_match=job_match,
                extracted_skills=extracted_skills,
            )
        
        # Disabled server-side chart generation (causes deadlocks and unused in frontend)
        chart_paths = {}
        
        # Score band & humanized breakdown
        score_band, score_class = _score_band_and_class(score)
        breakdown_display = _humanize_breakdown(breakdown)

        word_count = len(resume_text.split())

        # New analysis features
        formatting_result = score_formatting(resume_text)
        readability_result = score_readability(resume_text)
        industry_result = detect_industry(resume_text)
        impact_result = analyze_impact(resume_text)
        skill_taxonomy = categorize_skills(extracted_skills)

        section_feedback = generate_section_feedback(
            text=resume_text,
            ats_breakdown=breakdown,
            work_experience=work_experience,
            education=education,
            extracted_skills=extracted_skills,
        )
        
        # Role-specific ATS (only if JD provided)
        role_ats = None
        if job_description:
            role_ats = score_role_specific_ats(
                resume_text=resume_text,
                job_description=job_description,
                base_ats_score=score,
            )

        # Keyword gap categories (only if JD + job_match)
        keyword_gaps = None
        if job_match and job_description:
            missing_for_gaps = []
            if job_review and job_review.get("missing_skills"):
                missing_for_gaps = job_review.get("missing_skills")
            else:
                missing_for_gaps = job_match.get("missing_keywords", [])
                
            current_score = (job_review or {}).get("match_score") or job_match.get("match_score", 0)

            keyword_gaps = categorise_keyword_gaps(
                resume_text=resume_text,
                job_description=job_description,
                current_missing=missing_for_gaps,
                current_score=current_score,
            )

        priority_roadmap = generate_priority_roadmap(
            breakdown=breakdown_display,
            impact_result=impact_result,
            readability_result=readability_result,
            keyword_gaps=keyword_gaps,
            word_count=word_count,
        )

    finally:
        # Always delete temp file; never persist user data.
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)

    if session.get("user_id") and is_db_available():
        save_analysis(
            user_id=session.get("user_id"),
            analysis_payload={
                "filename": filename_safe,
                "score": score,
                "score_band": score_band,
                "score_class": score_class,
                "word_count": word_count,
                "job_description_provided": bool(job_description),
                "match_score": (
                    (job_match or {}).get("match_score") if job_match else None
                ),
            },
        )

    return render_template(
        "result.html",
        filename=filename_safe,
        score=score,
        score_band=score_band,
        score_class=score_class,
        breakdown=breakdown_display,
        suggestions=suggestions,
        name=name,
        email=email,
        phone=phone,
        summary=summary,
        github=github,
        linkedin=linkedin,
        extracted_skills=extracted_skills,
        extracted_keywords=extracted_keywords,
        work_experience=work_experience,
        education=education,
        certificates=certificates,
        projects=projects,
        job_match=job_match,
        chart_paths=chart_paths,
        word_count=word_count,
        job_description=job_description,
        formatting_result=formatting_result,
        readability_result=readability_result,
        industry_result=industry_result,
        impact_result=impact_result,
        skill_taxonomy=skill_taxonomy,
        priority_roadmap=priority_roadmap,
        section_feedback=section_feedback,
        role_ats=role_ats,
        keyword_gaps=keyword_gaps,
        job_review=job_review,
    )


@main_bp.route("/api/rewrite-bullet", methods=["POST"])
def api_rewrite_bullet():
    data = request.get_json()
    if not data or "bullet" not in data:
        return jsonify({"error": "Missing bullet text"}), 400
    
    job_description = str(data.get("job_description", "") or "")
    variations = rewrite_bullet(data["bullet"], job_description=job_description)
    return jsonify({"variations": variations})


@main_bp.route("/api/download-ats-pdf", methods=["POST"])
def api_download_ats_pdf():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing resume data"}), 400
    
    try:
        pdf_bytes = generate_ats_pdf_bytes(data)
        return send_file(
            io.BytesIO(pdf_bytes),
            as_attachment=True,
            download_name="ATS_Optimized_Resume.pdf",
            mimetype="application/pdf"
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"[PDF Gen Error] {e}")
        return jsonify({"error": "Failed to generate PDF"}), 500


@main_bp.route("/api/export-markdown", methods=["POST"])
def api_export_markdown():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing resume data"}), 400

    markdown_text = format_resume_markdown(data)
    return send_file(
        io.BytesIO(markdown_text.encode("utf-8")),
        as_attachment=True,
        download_name="ATS_Optimized_Resume.md",
        mimetype="text/markdown; charset=utf-8",
    )

@main_bp.route("/api/generate-cover-letter", methods=["POST"])
def api_generate_cover_letter():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing data"}), 400
        
    job_description = data.get("job_description", "")
    if not job_description:
        return jsonify({"error": "Job description is required to generate a cover letter."}), 400
        
    try:
        cover_letter = generate_cover_letter(data, job_description)
        return jsonify({"cover_letter": cover_letter})
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"[Cover Letter Route Error] {e}")
        return jsonify({"error": "Failed to generate Cover Letter"}), 500


@main_bp.route("/api/interview-questions", methods=["POST"])
def api_interview_questions():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing resume profile data"}), 400

    job_description = str(data.get("job_description", "") or "")
    try:
        questions = generate_interview_questions(data, job_description)
        return jsonify({"questions": questions})
    except Exception as e:
        print(f"[Interview Prep Route Error] {e}")
        return jsonify({"error": "Failed to generate interview questions"}), 500


@main_bp.route("/api/rescore", methods=["POST"])
def api_rescore():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing resume data"}), 400

    reconstructed_text = _reconstruct_resume_text(data)
    if not reconstructed_text.strip():
        return jsonify({"error": "Resume content is empty"}), 400

    ats_entities = {
        "name": data.get("name", ""),
        "email": data.get("email", ""),
        "phone": data.get("phone", ""),
        "skills": data.get("skills", []),
        "experience": data.get("experience", []),
        "education": data.get("education", []),
    }
    ats_result = calculate_ats_score(reconstructed_text, entities=ats_entities)
    score = ats_result.get("score", 0)
    score_band, score_class = _score_band_and_class(score)
    breakdown_display = _humanize_breakdown(ats_result.get("breakdown", {}))
    impact_result = analyze_impact(reconstructed_text)
    wc = len(reconstructed_text.split())
    roadmap = generate_priority_roadmap(
        breakdown=breakdown_display,
        impact_result=impact_result,
        word_count=wc,
    )

    return jsonify({
        "score": score,
        "score_band": score_band,
        "score_class": score_class,
        "breakdown": breakdown_display,
        "word_count": wc,
        "impact": impact_result,
        "skill_taxonomy": categorize_skills(data.get("skills", [])),
        "priority_roadmap": roadmap,
    })


@main_bp.route("/api/compare-resumes", methods=["POST"])
def api_compare_resumes():
    data = request.get_json()
    if not data or "baseline" not in data or "updated" not in data:
        return jsonify({"error": "Both 'baseline' and 'updated' snapshots are required"}), 400

    comparison = compare_resume_versions(data["baseline"], data["updated"])
    return jsonify(comparison)


@main_bp.route("/api/analyse-json", methods=["POST"])
def api_analyse_json():
    """Programmatic JSON API for ATS, impact, readability, formatting, and roadmap scoring."""
    data = request.get_json()
    if not data or not str(data.get("resume_text", "")).strip():
        return jsonify({"error": "Missing 'resume_text' field"}), 400

    resume_text = str(data.get("resume_text", "")).strip()
    if len(resume_text) < 50:
        return jsonify({"error": "Resume text must be at least 50 characters."}), 400

    job_description = str(data.get("job_description", "") or "").strip()
    entities_result = extract_entities(resume_text)
    extracted_skills = extract_skills_from_keywords(entities_result.get("skills", []))
    work_experience = entities_result.get("experience") or extract_work_experience(resume_text)
    education = entities_result.get("education") or extract_education(resume_text)
    name = entities_result.get("name") or extract_name_fallback(resume_text)

    ats_entities = {
        "name": name,
        "email": entities_result.get("email", ""),
        "phone": entities_result.get("phone", ""),
        "skills": extracted_skills,
        "experience": work_experience,
        "education": education,
    }
    ats_result = calculate_ats_score(resume_text, entities=ats_entities)
    score = ats_result.get("score", 0)
    score_band, score_class = _score_band_and_class(score)
    breakdown_display = _humanize_breakdown(ats_result.get("breakdown", {}))
    wc = len(resume_text.split())

    formatting_result = score_formatting(resume_text)
    readability_result = score_readability(resume_text)
    industry_result = detect_industry(resume_text)
    impact_result = analyze_impact(resume_text)
    skill_taxonomy = categorize_skills(extracted_skills)
    role_ats = (
        score_role_specific_ats(resume_text, job_description, base_ats_score=score)
        if job_description
        else None
    )
    roadmap = generate_priority_roadmap(
        breakdown=breakdown_display,
        impact_result=impact_result,
        readability_result=readability_result,
        word_count=wc,
    )

    return jsonify({
        "score": score,
        "score_band": score_band,
        "score_class": score_class,
        "word_count": wc,
        "breakdown": breakdown_display,
        "skills": extracted_skills,
        "skill_taxonomy": skill_taxonomy,
        "impact": impact_result,
        "readability": readability_result,
        "formatting": formatting_result,
        "industry": industry_result,
        "role_ats": role_ats,
        "priority_roadmap": roadmap,
    })