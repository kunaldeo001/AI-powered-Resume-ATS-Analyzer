from typing import Dict, Any, List, Optional


PRIORITY_RANK = {"High": 0, "Medium": 1, "Quick Win": 2}


def generate_priority_roadmap(
    breakdown: Dict[str, Dict[str, Any]],
    impact_result: Optional[Dict[str, Any]] = None,
    readability_result: Optional[Dict[str, Any]] = None,
    keyword_gaps: Optional[Dict[str, Any]] = None,
    word_count: int = 0,
) -> List[Dict[str, Any]]:
    """
    Generate a prioritized list of concrete resume fixes ranked by impact
    and estimated ATS/match point gain.
    """
    items: List[Dict[str, Any]] = []

    def _add(priority: str, title: str, detail: str, gain: int) -> None:
        items.append({
            "priority": priority,
            "title": title,
            "detail": detail,
            "estimated_gain": max(1, int(gain)),
        })

    # 1. Inspect ATS breakdown categories for largest point deficits
    for category, vals in (breakdown or {}).items():
        if not isinstance(vals, dict):
            continue
        earned = int(vals.get("earned", 0) or 0)
        total = int(vals.get("total", 0) or 0)
        deficit = max(0, total - earned)
        if deficit <= 0:
            continue

        cat_lower = category.lower()
        if "contact" in cat_lower:
            _add(
                "High",
                "Complete Contact Header",
                "Ensure your full name, professional email (not matching name verbatim issues), and phone number are clearly listed at the top.",
                deficit,
            )
        elif "skill" in cat_lower:
            _add(
                "High",
                "Expand Dedicated Technical Skills Section",
                "Use a clear 'Technical Skills' header and include at least 6+ relevant tools, languages, and frameworks.",
                deficit,
            )
        elif "experience" in cat_lower:
            _add(
                "High",
                "Strengthen Work / Project Experience",
                "Add structured roles or impactful projects with organization names, dates, and outcome-driven bullet points.",
                deficit,
            )
        elif "action" in cat_lower or "keyword" in cat_lower:
            _add(
                "High",
                "Upgrade Bullet Openers with Action Verbs",
                "Lead bullets with strong action verbs (Engineered, Built, Automated, Led, Optimized) and domain terms.",
                deficit,
            )
        elif "education" in cat_lower:
            _add(
                "Medium",
                "Clarify Education Credentials",
                "Include an 'Education' section header with your degree title, institution name, and graduation year.",
                deficit,
            )
        elif "length" in cat_lower:
            msg = (
                f"Your resume is currently {word_count} words. Aim for 300–800 words for optimal ATS density."
                if word_count
                else "Keep resume length within the 300–800 word ATS sweet spot."
            )
            _add("Medium", "Optimize Resume Length", msg, deficit)

    # 2. Quantified impact & weak phrase checks
    if impact_result:
        metrics_count = int(impact_result.get("metrics_count", 0) or 0)
        if metrics_count < 3:
            _add(
                "High",
                "Quantify Achievements with Numbers",
                "Add measurable outcomes such as percentages ('40% faster'), currency savings ('$20k'), or scale ('50k+ users').",
                8,
            )
        weak_phrases = impact_result.get("weak_phrases") or []
        if weak_phrases:
            sample = ", ".join(f'"{w["phrase"]}"' for w in weak_phrases[:3])
            _add(
                "Quick Win",
                "Replace Passive Phrases",
                f"Swap weak openers like {sample} with direct ownership verbs (Owned, Engineered, Delivered).",
                min(6, len(weak_phrases) * 2),
            )
        repeated = impact_result.get("repeated_verbs") or []
        if repeated:
            verbs_txt = ", ".join(f'{r["verb"]} (x{r["count"]})' for r in repeated[:3])
            _add(
                "Quick Win",
                "Diversify Repeated Action Verbs",
                f"Vary frequently repeated verbs ({verbs_txt}) using the AI Bullet Rewriter.",
                3,
            )

    # 3. Readability check
    if readability_result:
        avg_len = int(readability_result.get("avg_sentence_length", 0) or 0)
        if avg_len > 22:
            _add(
                "Medium",
                "Tighten Long Bullet Sentences",
                f"Average sentence length is {avg_len} words. Split dense bullets to under 20 words for 6-second recruiter scanning.",
                4,
            )

    # 4. JD Keyword Gap simulation
    if keyword_gaps and isinstance(keyword_gaps.get("simulation"), dict):
        sim = keyword_gaps["simulation"]
        kws = sim.get("keywords_to_add") or []
        gain = int(sim.get("score_gain", 0) or 0)
        if kws and gain > 0:
            _add(
                "High",
                "Bridge Target Job Description Gaps",
                f"Naturally incorporate high-priority missing terms: {', '.join(kws[:5])}.",
                gain,
            )

    items.sort(key=lambda x: (PRIORITY_RANK.get(x["priority"], 9), -x["estimated_gain"]))
    return items[:7]
