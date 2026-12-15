from typing import Dict, List, Any


DOMAIN_TAXONOMY: Dict[str, set] = {
    "Languages": {
        "python", "java", "javascript", "typescript", "c", "c++", "cpp", "c#",
        "csharp", "go", "golang", "rust", "ruby", "php", "swift", "kotlin", "r",
        "scala", "sql", "bash", "shell",
    },
    "Frontend & UI": {
        "react", "reactjs", "next.js", "nextjs", "vue", "vuejs", "angular",
        "html", "html5", "css", "css3", "tailwind", "tailwindcss", "bootstrap",
        "sass", "redux", "svelte", "figma",
    },
    "Backend & APIs": {
        "flask", "django", "fastapi", "node", "nodejs", "node.js", "express",
        "expressjs", "spring", "spring boot", "rest", "rest api", "graphql",
        "grpc", "microservices", "celery", "gunicorn",
    },
    "Databases & Caching": {
        "mongodb", "postgresql", "postgres", "mysql", "sqlite", "redis",
        "elasticsearch", "dynamodb", "firebase", "cassandra", "oracle", "nosql",
    },
    "Cloud & DevOps": {
        "aws", "gcp", "azure", "docker", "kubernetes", "k8s", "terraform",
        "ansible", "jenkins", "github actions", "ci/cd", "linux", "nginx",
        "vercel", "heroku", "render",
    },
    "AI / ML & Data": {
        "machine learning", "deep learning", "nlp", "llm", "gemini", "openai",
        "hugging face", "huggingface", "pytorch", "tensorflow", "scikit-learn",
        "pandas", "numpy", "matplotlib", "langchain", "rag", "data science",
    },
    "Tools & Testing": {
        "git", "github", "gitlab", "pytest", "unittest", "jest", "cypress",
        "selenium", "postman", "jira", "swagger",
    },
}


def categorize_skills(skills: List[str]) -> Dict[str, Any]:
    """
    Group extracted skills into technical domains and compute stack breadth.
    """
    if not skills:
        return {
            "domains": {},
            "domain_count": 0,
            "total_skills": 0,
            "breadth_score": 0,
            "profile_label": "Emerging Profile",
        }

    domains: Dict[str, List[str]] = {}
    other_skills: List[str] = []

    for skill in skills:
        s_clean = str(skill).strip()
        if not s_clean:
            continue
        s_lower = s_clean.lower()
        matched_domain = None
        for domain, vocab in DOMAIN_TAXONOMY.items():
            if s_lower in vocab or any(v in s_lower for v in vocab if len(v) >= 4):
                matched_domain = domain
                break
        if matched_domain:
            domains.setdefault(matched_domain, [])
            if s_clean not in domains[matched_domain]:
                domains[matched_domain].append(s_clean)
        else:
            if s_clean not in other_skills:
                other_skills.append(s_clean)

    if other_skills:
        domains["Domain & Other"] = other_skills

    core_domain_count = len([d for d in domains if d != "Domain & Other"])
    breadth_score = min(100, core_domain_count * 16 + min(20, len(skills) * 2))

    if core_domain_count >= 5:
        profile_label = "Full-Stack / Cross-Domain"
    elif core_domain_count >= 3:
        profile_label = "Multi-Disciplinary Builder"
    elif core_domain_count >= 1:
        profile_label = "Focused Specialist"
    else:
        profile_label = "Emerging Profile"

    return {
        "domains": domains,
        "domain_count": len(domains),
        "total_skills": len(skills),
        "breadth_score": breadth_score,
        "profile_label": profile_label,
    }
