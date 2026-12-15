import re
from typing import Dict, Any, List
from app.utils.helpers import ACTION_VERBS


WEAK_PHRASE_REPLACEMENTS: Dict[str, str] = {
    "responsible for": "Owned / Spearheaded",
    "worked on": "Engineered / Built",
    "helped with": "Collaborated to deliver",
    "assisted in": "Contributed directly to",
    "duties included": "Executed / Managed",
    "tasked with": "Delivered / Architected",
    "involved in": "Drove / Implemented",
    "participated in": "Partnered to launch",
    "handled": "Managed / Resolved",
}

METRIC_PATTERNS = [
    r'\b\d+(?:\.\d+)?%',
    r'[$₹€£]\s?\d[\d,]*(?:\.\d+)?\s?(?:[kKmMbB]|million|billion|lakh|crore)?\b',
    r'\b\d+(?:\.\d+)?x\b',
    r'\b\d[\d,]*\+\s*(?:users|customers|clients|requests|apis|endpoints|projects|engineers|members|hours|days)\b',
    r'\b(?:team of|led)\s+\d+\b',
    r'\b\d+(?:\.\d+)?\s*(?:ms|sec|seconds|minutes|hours)\b',
]


def analyze_impact(resume_text: str) -> Dict[str, Any]:
    """
    Analyze resume text for quantified impact metrics, strong action verbs,
    and weak passive phrasing.
    """
    if not resume_text or not resume_text.strip():
        return {
            "impact_score": 0,
            "impact_band": "Needs Quantification",
            "metrics_found": [],
            "metrics_count": 0,
            "strong_verbs": [],
            "repeated_verbs": [],
            "weak_phrases": [],
            "bullet_count": 0,
            "quantified_bullets": 0,
            "quantified_ratio": 0,
        }

    text_lower = resume_text.lower()

    # 1. Extract quantified metrics (deduplicated, preserving order)
    metrics_found: List[str] = []
    seen_metrics = set()
    for pattern in METRIC_PATTERNS:
        for match in re.findall(pattern, resume_text, flags=re.IGNORECASE):
            cleaned = match.strip()
            key = cleaned.lower()
            if cleaned and key not in seen_metrics:
                seen_metrics.add(key)
                metrics_found.append(cleaned)

    # 2. Strong action verbs (word-boundary match) + repetition check
    verb_counts: Dict[str, int] = {}
    for verb in ACTION_VERBS:
        matches = re.findall(rf'\b{re.escape(verb)}\b', text_lower)
        if matches:
            verb_counts[verb.title()] = len(matches)

    strong_verbs = sorted(verb_counts.keys())
    repeated_verbs = [
        {"verb": verb, "count": count}
        for verb, count in sorted(verb_counts.items(), key=lambda item: (-item[1], item[0]))
        if count >= 3
    ]

    # 3. Weak / passive phrases with actionable replacement hints
    weak_phrases = []
    for phrase, suggestion in WEAK_PHRASE_REPLACEMENTS.items():
        if re.search(rf'\b{re.escape(phrase)}\b', text_lower):
            weak_phrases.append({"phrase": phrase, "suggestion": suggestion})

    # 4. Bullet lines & quantified bullet ratio
    lines = [ln.strip() for ln in resume_text.splitlines() if ln.strip()]
    bullet_lines = [
        ln for ln in lines
        if re.match(r'^(?:[-*•▪◦]|\d+[.)])\s+', ln)
    ]
    bullet_count = len(bullet_lines)
    quantified_bullets = 0
    for b in bullet_lines:
        if any(re.search(p, b, flags=re.IGNORECASE) for p in METRIC_PATTERNS):
            quantified_bullets += 1

    quantified_ratio = (
        round((quantified_bullets / bullet_count) * 100)
        if bullet_count > 0
        else (min(100, len(metrics_found) * 20) if metrics_found else 0)
    )

    # 5. Compute balanced Impact Score (0-100)
    metric_pts = min(45, len(metrics_found) * 9)
    verb_pts = min(35, len(strong_verbs) * 4)
    ratio_pts = min(20, round(quantified_ratio * 0.2))
    penalty = min(20, len(weak_phrases) * 5)

    impact_score = max(0, min(100, metric_pts + verb_pts + ratio_pts - penalty))

    if impact_score >= 75:
        impact_band = "High Impact"
    elif impact_score >= 45:
        impact_band = "Moderate Impact"
    else:
        impact_band = "Needs Quantification"

    return {
        "impact_score": impact_score,
        "impact_band": impact_band,
        "metrics_found": metrics_found[:12],
        "metrics_count": len(metrics_found),
        "strong_verbs": strong_verbs[:15],
        "repeated_verbs": repeated_verbs[:6],
        "weak_phrases": weak_phrases,
        "bullet_count": bullet_count,
        "quantified_bullets": quantified_bullets,
        "quantified_ratio": quantified_ratio,
    }

