"""
Role-specific ATS scoring when a job description is provided.
Re-weights the standard ATS score based on JD keyword density.
No hardcoded role names - all dynamic from JD content.
"""
import re
from collections import Counter
from app.utils.helpers import extract_keywords, KNOWN_SKILLS
from app.services.matcher import STOPWORDS


def score_role_specific_ats(
    resume_text: str,
    job_description: str,
    base_ats_score: int,
) -> dict:
    """
    Adjusts ATS score based on alignment with job description.

    Returns:
    {
        "adjusted_score": int,
        "base_score": int,
        "adjustment": int,
        "jd_keywords": list[str],
        "matched_jd_kw": list[str],
        "coverage_pct": int,
        "recommendation": str,
    }
    """
    # Extract meaningful words from JD
    # Strip stop words dynamically using O(1) set lookup
    stop_words = set(STOPWORDS)

    # Extract words 3+ chars, not stop words
    jd_words = re.findall(r'\b[a-zA-Z][a-zA-Z0-9+#.]*\b',
                          job_description.lower())
    jd_words = [
        w for w in jd_words
        if len(w) >= 3 and w not in stop_words
    ]

    # Get top keywords by frequency (meaningful terms repeat)
    word_freq = Counter(jd_words)
    jd_keywords = [
        word for word, count in word_freq.most_common(30)
        if count >= 1
    ]

    # Match against resume using word boundaries to prevent substring false positives
    resume_lower = resume_text.lower()
    matched = [
        kw for kw in jd_keywords
        if re.search(rf'(?<!\w){re.escape(kw)}(?!\w)', resume_lower)
    ]
    coverage_pct = int(
        len(matched) / max(len(jd_keywords), 1) * 100
    )

    # Calculate adjustment
    # Coverage >= 70% -> boost +5 to +10
    # Coverage 40-70% -> no change
    # Coverage < 40%  -> penalise -5 to -15
    if coverage_pct >= 70:
        adjustment = min(10, int((coverage_pct - 70) / 3))
    elif coverage_pct >= 40:
        adjustment = 0
    else:
        adjustment = -1 * min(15, int((40 - coverage_pct) / 3))

    # Adjusted score should never go below base score
    adjusted_score = max(base_ats_score, min(100, base_ats_score + adjustment))
    # Recalculate delta based on actual adjustment applied
    delta = adjusted_score - base_ats_score

    # Recommendation
    if coverage_pct >= 70:
        recommendation = (
            f"Strong keyword alignment with this role "
            f"({coverage_pct}% coverage). "
            f"Your resume is well-targeted."
        )
    elif coverage_pct >= 40:
        recommendation = (
            f"Moderate keyword coverage ({coverage_pct}%). "
            f"Add more role-specific terms from the job "
            f"description to improve your chances."
        )
    else:
        recommendation = (
            f"Low keyword coverage ({coverage_pct}%). "
            f"Your resume needs significant tailoring for "
            f"this specific role."
        )

    return {
        "adjusted_score": adjusted_score,
        "base_score": base_ats_score,
        "adjustment": delta,
        "jd_keywords": jd_keywords[:20],
        "matched_jd_kw": matched,
        "coverage_pct": coverage_pct,
        "recommendation": recommendation,
    }
