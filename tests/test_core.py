import importlib.util
import os
import sys
import types
import unittest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)


def _load_module(module_name: str, rel_path: str):
    """Load a module directly without triggering app/__init__.py side effects."""
    full_path = os.path.join(ROOT_DIR, rel_path)
    spec = importlib.util.spec_from_file_location(module_name, full_path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


# Ensure package namespaces exist so submodule imports resolve cleanly even without dotenv
for pkg, rel in [("app", "app"), ("app.utils", "app/utils"), ("app.services", "app/services")]:
    if pkg not in sys.modules:
        pkg_mod = types.ModuleType(pkg)
        pkg_mod.__path__ = [os.path.join(ROOT_DIR, rel)]
        sys.modules[pkg] = pkg_mod

# Stub google.genai only when running in a minimal environment without google-genai installed
if "google" not in sys.modules:
    try:
        import google.genai  # noqa: F401
    except ImportError:
        google_pkg = types.ModuleType("google")
        genai_mod = types.ModuleType("google.genai")
        genai_mod.Client = object
        google_pkg.genai = genai_mod
        sys.modules["google"] = google_pkg
        sys.modules["google.genai"] = genai_mod

helpers = _load_module("app.utils.helpers", "app/utils/helpers.py")
impact_analyzer = _load_module("app.services.impact_analyzer", "app/services/impact_analyzer.py")
ats_scorer = _load_module("app.services.ats_scorer", "app/services/ats_scorer.py")
readability_scorer = _load_module("app.services.readability_scorer", "app/services/readability_scorer.py")
formatting_scorer = _load_module("app.services.formatting_scorer", "app/services/formatting_scorer.py")
industry_detector = _load_module("app.services.industry_detector", "app/services/industry_detector.py")
interview_prep = _load_module("app.services.interview_prep", "app/services/interview_prep.py")
skill_taxonomy = _load_module("app.services.skill_taxonomy", "app/services/skill_taxonomy.py")
resume_comparator = _load_module("app.services.resume_comparator", "app/services/resume_comparator.py")

for mod_name, attrs in [("PyPDF2", {"PdfReader": object}), ("docx", {"Document": object})]:
    if mod_name not in sys.modules:
        try:
            __import__(mod_name)
        except ImportError:
            stub = types.ModuleType(mod_name)
            for k, v in attrs.items():
                setattr(stub, k, v)
            sys.modules[mod_name] = stub

parser = _load_module("app.services.parser", "app/services/parser.py")
roadmap_generator = _load_module("app.services.roadmap_generator", "app/services/roadmap_generator.py")
matcher = _load_module("app.services.matcher", "app/services/matcher.py")
role_ats_scorer = _load_module("app.services.role_ats_scorer", "app/services/role_ats_scorer.py")
cache_utils = _load_module("app.utils.cache", "app/utils/cache.py")
markdown_exporter = _load_module("app.services.markdown_exporter", "app/services/markdown_exporter.py")
bullet_rewriter = _load_module("app.services.bullet_rewriter", "app/services/bullet_rewriter.py")
jd_review = _load_module("app.services.jd_review", "app/services/jd_review.py")

for mod_name, attrs in [
    ("bson", {"ObjectId": lambda x: x}),
    ("pymongo", {"MongoClient": object}),
    ("pymongo.errors", {"DuplicateKeyError": Exception, "PyMongoError": Exception}),
]:
    if mod_name not in sys.modules:
        try:
            __import__(mod_name)
        except ImportError:
            stub = types.ModuleType(mod_name)
            for k, v in attrs.items():
                setattr(stub, k, v)
            sys.modules[mod_name] = stub

db_models = _load_module("app.models.db", "app/models/db.py")


SAMPLE_RESUME = """
Kunal Deo
dev.profile@example.com | +91 9876543210
https://github.com/kunaldeo001 | https://linkedin.com/in/kunaldeo

Summary
Software Engineer with 3+ years of experience building Python, Flask, and AI microservices.

Technical Skills
Python, Flask, JavaScript, React, MongoDB, Redis, Docker, SQL, Git

Work Experience
Senior Software Engineer at CloudTech (Jan 2023 - Present)
- Engineered REST APIs in Flask reducing response latency by 40% for 50k+ users.
- Automated CI/CD deployment pipelines with Docker, saving 5 hours per week.
- Led team of 4 developers to launch Redis caching and cut infrastructure costs by $20k.

Education
B.Tech in Computer Science, National Institute of Technology, 2022
"""


class TestCoreServices(unittest.TestCase):
    def test_impact_analyzer_metrics_and_verbs(self):
        result = impact_analyzer.analyze_impact(SAMPLE_RESUME)
        self.assertGreaterEqual(result["impact_score"], 60)
        self.assertGreaterEqual(result["metrics_count"], 3)
        self.assertIn("40%", result["metrics_found"])
        self.assertIn("Engineered", result["strong_verbs"])
        self.assertEqual(result["bullet_count"], 3)
        self.assertEqual(result["quantified_bullets"], 3)
        self.assertEqual(result["quantified_ratio"], 100)

    def test_impact_analyzer_weak_phrases(self):
        weak_text = "- Responsible for backend APIs.\n- Worked on database migrations."
        result = impact_analyzer.analyze_impact(weak_text)
        phrases = [w["phrase"] for w in result["weak_phrases"]]
        self.assertIn("responsible for", phrases)
        self.assertIn("worked on", phrases)

    def test_ats_scorer_high_quality_resume(self):
        entities = {
            "name": "Kunal Deo",
            "email": "dev.profile@example.com",
            "phone": "+91 9876543210",
            "skills": ["Python", "Flask", "React", "MongoDB", "Redis", "Docker"],
            "experience": [{"title": "Senior Software Engineer", "company": "CloudTech"}],
            "education": [{"degree": "B.Tech", "institution": "NIT"}],
        }
        result = ats_scorer.calculate_ats_score(SAMPLE_RESUME, entities=entities)
        self.assertGreaterEqual(result["score"], 65)
        self.assertIn("contact_info", result["breakdown"])
        self.assertEqual(result["breakdown"]["contact_info"], 20)
        self.assertEqual(result["breakdown"]["skills_section"], 20)

    def test_interview_prep_fallback_questions(self):
        profile = {
            "skills": ["Python", "Flask", "Docker"],
            "projects": [{"title": "AI Resume Analyzer"}],
            "experience": [{"title": "Software Engineer"}],
        }
        questions = interview_prep._fallback_questions(
            profile, job_description="Looking for Python and Flask engineer"
        )
        self.assertEqual(len(questions), 6)
        for q in questions:
            self.assertIn("category", q)
            self.assertIn("question", q)
            self.assertIn("tip", q)
            self.assertTrue(len(q["question"]) > 10)

    def test_readability_formatting_and_industry(self):
        readability = readability_scorer.score_readability(SAMPLE_RESUME)
        formatting = formatting_scorer.score_formatting(SAMPLE_RESUME)
        industry = industry_detector.detect_industry(SAMPLE_RESUME)
        self.assertIn("score", readability)
        self.assertIn("passes", formatting)
        self.assertIn("primary", industry)

    def test_impact_analyzer_repeated_verbs(self):
        rep_text = (
            "- Built API gateway.\n"
            "- Built dashboard UI.\n"
            "- Built auth service.\n"
        )
        result = impact_analyzer.analyze_impact(rep_text)
        repeated = {item["verb"]: item["count"] for item in result["repeated_verbs"]}
        self.assertEqual(repeated.get("Built"), 3)

    def test_skill_taxonomy_categorization(self):
        skills = ["Python", "React", "Flask", "MongoDB", "Docker", "PyTorch", "Git"]
        res = skill_taxonomy.categorize_skills(skills)
        self.assertGreaterEqual(res["domain_count"], 5)
        self.assertIn("Languages", res["domains"])
        self.assertIn("Cloud & DevOps", res["domains"])
        self.assertEqual(res["profile_label"], "Full-Stack / Cross-Domain")

    def test_resume_comparator_deltas(self):
        baseline = {
            "score": 68,
            "impact_score": 50,
            "word_count": 280,
            "skills": ["Python", "Flask"],
            "breakdown": {"Skills": {"earned": 12, "total": 20}},
        }
        updated = {
            "score": 84,
            "impact_score": 78,
            "word_count": 410,
            "skills": ["Python", "Flask", "Docker"],
            "breakdown": {"Skills": {"earned": 18, "total": 20}},
        }
        diff = resume_comparator.compare_resume_versions(baseline, updated)
        self.assertEqual(diff["score_delta"], 16)
        self.assertEqual(diff["impact_delta"], 28)
        self.assertEqual(diff["added_skills"], ["Docker"])
        self.assertEqual(diff["category_deltas"][0]["delta"], 6)

    def test_parser_preserves_bullets(self):
        raw = "Experience\n• Built scalable API   with   Flask\n▪ Reduced latency by 30%"
        cleaned = parser._clean_extracted_lines(raw)
        self.assertIn("• Built scalable API with Flask", cleaned)
        self.assertIn("▪ Reduced latency by 30%", cleaned)

    def test_priority_roadmap_ordering_and_gains(self):
        breakdown = {
            "Contact Information": {"earned": 13, "total": 20},
            "Skills": {"earned": 12, "total": 20},
        }
        impact = {"metrics_count": 1, "weak_phrases": [{"phrase": "worked on", "suggestion": "Built"}], "repeated_verbs": []}
        roadmap = roadmap_generator.generate_priority_roadmap(breakdown, impact_result=impact, word_count=220)
        self.assertGreaterEqual(len(roadmap), 3)
        self.assertEqual(roadmap[0]["priority"], "High")
        self.assertGreater(roadmap[0]["estimated_gain"], 0)

    def test_role_ats_word_boundary_matching(self):
        resume_txt = "Developed capital investment dashboard using digital analytics."
        jd_txt = "Seeking engineer skilled in api and git workflows."
        res = role_ats_scorer.score_role_specific_ats(resume_txt, jd_txt, base_ats_score=60)
        self.assertNotIn("api", res["matched_jd_kw"])
        self.assertNotIn("git", res["matched_jd_kw"])

    def test_cache_sha256_and_memory_roundtrip(self):
        key = cache_utils.get_cache_key("ats", "sample payload")
        self.assertTrue(key.startswith("ats:"))
        self.assertEqual(len(key.split(":")[1]), 64)
        cache_utils.set_cached_json(key, {"score": 91}, expire_seconds=60)
        loaded = cache_utils.get_cached_json(key)
        self.assertEqual(loaded, {"score": 91})

    def test_markdown_exporter_formatting(self):
        md = markdown_exporter.format_resume_markdown({
            "name": "Kunal Deo",
            "email": "dev.profile@example.com",
            "skills": ["Python", "Flask"],
            "experience": [{"title": "Engineer", "company": "Acme", "duration": "2024", "description": ["Built API"]}],
        })
        self.assertIn("# Kunal Deo", md)
        self.assertIn("## Technical Skills", md)
        self.assertIn("- Built API", md)

    def test_bullet_rewriter_fallback_with_jd(self):
        old_key = os.environ.pop("GEMINI_API_KEY", None)
        try:
            variations = bullet_rewriter.rewrite_bullet("Built backend services", job_description="Python Flask")
            self.assertEqual(len(variations), 3)
            self.assertTrue(all("Built backend services" in v for v in variations))
        finally:
            if old_key is not None:
                os.environ["GEMINI_API_KEY"] = old_key

    def test_clean_json_response_strips_fences(self):
        raw = '```json\n{"match_score": 85}\n```'
        self.assertEqual(helpers.clean_json_response(raw), '{"match_score": 85}')

    def test_jd_review_fallback_includes_jd_analysis(self):
        old_key = os.environ.pop("GEMINI_API_KEY", None)
        try:
            jd_txt = "Required: Python and Flask.\nMinimum 4+ years of experience."
            res = jd_review.generate_jd_review(
                SAMPLE_RESUME,
                jd_txt,
                job_match={"match_score": 72, "matched_keywords": ["python"], "missing_keywords": ["aws"]},
            )
            self.assertEqual(res["source"], "fallback")
            self.assertEqual(res["jd_analysis"]["experience_level"], "Mid-level")
            self.assertTrue(len(res["jd_analysis"]["required_skills"]) >= 1)
        finally:
            if old_key is not None:
                os.environ["GEMINI_API_KEY"] = old_key

    def test_delete_user_analysis_safe_when_db_disabled(self):
        self.assertFalse(db_models.delete_user_analysis("invalid", "invalid"))

    def test_readability_word_boundary_verbs_and_scan_time(self):
        txt = "Enabled fast deployments and failed no checks. Built scalable APIs."
        res = readability_scorer.score_readability(txt)
        self.assertGreater(res["estimated_read_seconds"], 0)
        self.assertEqual(res["word_count"], len(txt.split()))
        # Only "built" is a real action verb here ("enabled"/"failed" should NOT match "led")
        self.assertTrue(any("Only 1 action verbs" in f for f in res["feedback"]))

    def test_industry_detector_word_boundary_no_false_match(self):
        txt = "Coordinated society events and semester schedule."
        res = industry_detector.detect_industry(txt)
        # "society" / "semester" must NOT trigger Cybersecurity ("soc") or Marketing ("sem") falsely
        self.assertEqual(res["scores"].get("Cybersecurity", 0), 0)
        self.assertEqual(res["scores"].get("Marketing", 0), 0)

    def test_readability_empty_or_short_includes_scan_time(self):
        res = readability_scorer.score_readability("Python Flask Docker")
        self.assertIn("estimated_read_seconds", res)
        self.assertEqual(res["word_count"], 3)


if __name__ == "__main__":
    unittest.main()
