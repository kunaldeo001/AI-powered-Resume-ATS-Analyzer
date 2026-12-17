from typing import Any, Dict, List


def format_resume_markdown(data: Dict[str, Any]) -> str:
    """
    Convert extracted/edited resume data into a clean, structured Markdown document.
    """
    lines: List[str] = []
    name = str(data.get("name") or "Applicant Name").strip()
    lines.append(f"# {name}")

    contact_parts = []
    for key in ("email", "phone", "linkedin", "github"):
        val = str(data.get(key) or "").strip()
        if val and val.lower() != "not detected":
            contact_parts.append(val)
    if contact_parts:
        lines.append(" | ".join(contact_parts))
    lines.append("")

    summary = str(data.get("summary") or "").strip()
    if summary:
        lines.extend(["## Professional Summary", "", summary, ""])

    skills = [str(s).strip() for s in (data.get("skills") or []) if str(s).strip()]
    if skills:
        lines.extend(["## Technical Skills", "", ", ".join(skills), ""])

    experience = data.get("experience") or []
    if experience:
        lines.extend(["## Work Experience", ""])
        for exp in experience:
            if not isinstance(exp, dict):
                continue
            title = str(exp.get("title") or "Role").strip()
            company = str(exp.get("company") or "").strip()
            duration = str(exp.get("duration") or "").strip()
            header = f"### {title}"
            if company:
                header += f" — {company}"
            if duration:
                header += f" ({duration})"
            lines.append(header)
            desc = exp.get("description") or []
            if isinstance(desc, str):
                desc = [desc]
            for bullet in desc:
                b = str(bullet).strip()
                if b:
                    lines.append(f"- {b}")
            lines.append("")

    projects = data.get("projects") or []
    if projects:
        lines.extend(["## Projects", ""])
        for proj in projects:
            if not isinstance(proj, dict):
                continue
            title = str(proj.get("title") or "Project").strip()
            lines.append(f"### {title}")
            desc = proj.get("description") or []
            if isinstance(desc, str):
                desc = [desc]
            for bullet in desc:
                b = str(bullet).strip()
                if b:
                    lines.append(f"- {b}")
            lines.append("")

    education = data.get("education") or []
    if education:
        lines.extend(["## Education", ""])
        for edu in education:
            if not isinstance(edu, dict):
                continue
            inst = str(edu.get("institution") or "Institution").strip()
            deg = str(edu.get("degree") or "").strip()
            year = str(edu.get("year") or "").strip()
            loc = str(edu.get("location") or "").strip()
            row = f"- **{inst}**"
            if deg:
                row += f" — {deg}"
            if loc:
                row += f", {loc}"
            if year:
                row += f" ({year})"
            lines.append(row)
        lines.append("")

    certs = [str(c).strip() for c in (data.get("certificates") or []) if str(c).strip()]
    if certs:
        lines.extend(["## Certifications", ""])
        for cert in certs:
            lines.append(f"- {cert}")
        lines.append("")

    return "\n".join(lines).strip() + "\n"
