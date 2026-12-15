from typing import Dict, Any, List


def compare_resume_versions(baseline: Dict[str, Any], updated: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compare a baseline resume snapshot against an edited/updated version
    and summarize ATS score, impact score, word count, and skill deltas.
    """
    base_score = int(baseline.get("score", 0) or 0)
    new_score = int(updated.get("score", 0) or 0)
    score_delta = new_score - base_score

    base_impact = int(baseline.get("impact_score", 0) or 0)
    new_impact = int(updated.get("impact_score", 0) or 0)
    impact_delta = new_impact - base_impact

    base_words = int(baseline.get("word_count", 0) or 0)
    new_words = int(updated.get("word_count", 0) or 0)

    base_skills_raw: List[str] = [str(s).strip() for s in (baseline.get("skills") or []) if str(s).strip()]
    new_skills_raw: List[str] = [str(s).strip() for s in (updated.get("skills") or []) if str(s).strip()]

    base_lower = {s.lower(): s for s in base_skills_raw}
    new_lower = {s.lower(): s for s in new_skills_raw}

    added_skills = [new_lower[k] for k in new_lower if k not in base_lower]
    removed_skills = [base_lower[k] for k in base_lower if k not in new_lower]

    category_deltas = []
    base_bd = baseline.get("breakdown") or {}
    new_bd = updated.get("breakdown") or {}
    for category, new_vals in new_bd.items():
        if not isinstance(new_vals, dict):
            continue
        new_earned = int(new_vals.get("earned", 0) or 0)
        old_earned = int((base_bd.get(category) or {}).get("earned", 0) or 0)
        if new_earned != old_earned:
            category_deltas.append({
                "category": category,
                "before": old_earned,
                "after": new_earned,
                "delta": new_earned - old_earned,
            })

    return {
        "before_score": base_score,
        "after_score": new_score,
        "score_delta": score_delta,
        "before_impact": base_impact,
        "after_impact": new_impact,
        "impact_delta": impact_delta,
        "before_words": base_words,
        "after_words": new_words,
        "added_skills": added_skills,
        "removed_skills": removed_skills,
        "category_deltas": category_deltas,
    }
