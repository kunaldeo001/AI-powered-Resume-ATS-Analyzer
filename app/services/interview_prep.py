import json
import os
import re
from typing import Any, Dict, List
from google import genai


def _clean_json_text(text: str) -> str:
    if not text:
        return ""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _fallback_questions(resume_data: Dict[str, Any], job_description: str = "") -> List[Dict[str, str]]:
    """
    Deterministic interview questions tailored to the candidate's extracted
    skills, projects, and optional job description when external AI is unavailable.
    """
    skills = resume_data.get("skills") or []
    projects = resume_data.get("projects") or []
    experience = resume_data.get("experience") or []

    top_skill = skills[0] if skills else "your primary programming stack"
    second_skill = skills[1] if len(skills) > 1 else "system architecture"
    project_name = (
        projects[0].get("title")
        if projects and isinstance(projects[0], dict) and projects[0].get("title")
        else "your flagship project"
    )
    role_name = (
        experience[0].get("title")
        if experience and isinstance(experience[0], dict) and experience[0].get("title")
        else "your most recent role"
    )

    questions = [
        {
            "category": "Technical",
            "question": f"How have you used {top_skill} in production, and what performance or scalability trade-offs did you handle?",
            "tip": f"Highlight concrete architecture decisions, bottlenecks solved, and measurable outcomes using {top_skill}.",
        },
        {
            "category": "Project Deep-Dive",
            "question": f"Walk me through the end-to-end architecture of {project_name}. What would you redesign if traffic grew 10x?",
            "tip": "Cover data flow, caching/database choices, failure handling, and scaling strategies.",
        },
        {
            "category": "Technical",
            "question": f"How do you ensure reliability, testing, and clean error handling when building solutions with {second_skill}?",
            "tip": "Mention automated testing, edge-case validation, observability, and deployment checks.",
        },
        {
            "category": "Behavioral",
            "question": f"Tell me about a challenging bug or tight deadline you faced in {role_name}. How did you prioritize and resolve it?",
            "tip": "Structure your answer using STAR (Situation, Task, Action, Result) with quantifiable impact.",
        },
        {
            "category": "Behavioral",
            "question": "Describe a time you disagreed with a teammate or stakeholder on a technical decision. How did you reach alignment?",
            "tip": "Focus on data-driven communication, trade-off analysis, and team outcomes.",
        },
    ]

    if job_description and job_description.strip():
        questions.append({
            "category": "Role Alignment",
            "question": "Which requirements in this job description align strongest with your past work, and how would you ramp up on any gaps in your first 30 days?",
            "tip": "Map 2-3 specific JD requirements directly to your experience and show a structured 30-60-90 day learning plan.",
        })
    else:
        questions.append({
            "category": "Role Alignment",
            "question": "What kind of engineering challenges and team impact are you targeting in your next role?",
            "tip": "Connect your strongest skills and measurable achievements to the value you bring on day one.",
        })

    return questions


def generate_interview_questions(
    resume_data: Dict[str, Any], job_description: str = ""
) -> List[Dict[str, str]]:
    """
    Generate 6 tailored interview questions (Technical, Project Deep-Dive, Behavioral,
    Role Alignment) using Gemini with Hugging Face and deterministic local fallback.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    skills = resume_data.get("skills", [])
    experience = resume_data.get("experience", [])
    projects = resume_data.get("projects", [])

    prompt = (
        "You are a senior technical interviewer and career coach. "
        "Based on the candidate profile and optional job description below, generate exactly 6 tailored interview questions. "
        "Include a mix of Technical, Project Deep-Dive, Behavioral, and Role Alignment categories. "
        "Return ONLY a JSON array of objects, each with keys: 'category', 'question', 'tip'.\n\n"
        f"Skills: {', '.join(skills[:20]) if isinstance(skills, list) else skills}\n"
        f"Experience: {json.dumps(experience)[:2000]}\n"
        f"Projects: {json.dumps(projects)[:1500]}\n"
        f"Job Description: {(job_description or 'Not provided')[:2500]}"
    )

    if api_key:
        try:
            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model=os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite"),
                contents=prompt,
                config={
                    "temperature": 0.5,
                    "response_mime_type": "application/json",
                },
            )
            cleaned = _clean_json_text(getattr(response, "text", "") or "")
            parsed = json.loads(cleaned)
            if isinstance(parsed, list) and parsed:
                valid = [
                    {
                        "category": str(item.get("category", "Technical")),
                        "question": str(item.get("question", "")),
                        "tip": str(item.get("tip", "")),
                    }
                    for item in parsed[:6]
                    if isinstance(item, dict) and item.get("question")
                ]
                if valid:
                    return valid
        except Exception as exc:
            print(f"[Interview Prep] Gemini failed: {exc}")

            try:
                from app.services.hf_client import _hf_generate
                hf_payload = _hf_generate(prompt, expect_json=True)
                if isinstance(hf_payload, list) and hf_payload:
                    valid = [
                        {
                            "category": str(item.get("category", "Technical")),
                            "question": str(item.get("question", "")),
                            "tip": str(item.get("tip", "")),
                        }
                        for item in hf_payload[:6]
                        if isinstance(item, dict) and item.get("question")
                    ]
                    if valid:
                        return valid
            except Exception as hf_exc:
                print(f"[Interview Prep] HF fallback failed: {hf_exc}")

    return _fallback_questions(resume_data, job_description)

