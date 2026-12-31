import unittest
from job_agent import CandidateProfile, JobPosting, match_job
from job_agent.__main__ import run_match


class MatcherTests(unittest.TestCase):
    def test_weighted_match_and_gaps(self):
        profile = CandidateProfile(("Python", "postgres", "Docker"))
        job = JobPosting("Engineer", "Synthetic Co", ("python", "PostgreSQL", "Java"), ("docker", "kafka"))
        result = match_job(profile, job)
        self.assertEqual(result.skill_match_score, 63.3)
        self.assertEqual(result.matched_required, ("postgresql", "python"))
        self.assertEqual(result.missing_required, ("java",))
        self.assertEqual(result.missing_preferred, ("kafka",))

    def test_deduplicates_and_normalizes(self):
        result = match_job(
            CandidateProfile((" TS ", "typescript", "Postgres")),
            JobPosting("Engineer", "Synthetic Co", (" TypeScript", "ts"), ("TS", "PostgreSQL")),
        )
        self.assertEqual(result.skill_match_score, 100)
        self.assertEqual(result.matched_required, ("typescript",))
        self.assertEqual(result.matched_preferred, ("postgresql",))

    def test_required_only(self):
        self.assertEqual(match_job(CandidateProfile(("Java",)), JobPosting("Engineer", "Synthetic Co", ("java", "sql"))).skill_match_score, 50)

    def test_preferred_only(self):
        self.assertEqual(match_job(CandidateProfile(("Java",)), JobPosting("Engineer", "Synthetic Co", preferred_skills=("java", "sql"))).skill_match_score, 50)

    def test_no_requirements_unscored(self):
        result = match_job(CandidateProfile(("Java",)), JobPosting("Engineer", "Synthetic Co"))
        self.assertIsNone(result.skill_match_score)

    def test_no_false_substring_matches(self):
        result = match_job(CandidateProfile(("JavaScript", "C++")), JobPosting("Engineer", "Synthetic Co", ("Java", "C")))
        self.assertEqual(result.skill_match_score, 0)
        self.assertEqual(result.missing_required, ("c", "java"))

    def test_no_empty_skills(self):
        with self.assertRaises(ValueError):
            CandidateProfile(("  ",))

    def test_no_string_collection(self):
        with self.assertRaises(ValueError):
            CandidateProfile("Python")

    def test_reject_invalid_job_title(self):
        with self.assertRaises(ValueError):
            JobPosting("", "Synthetic Co")

    def test_cli_json_schema(self):
        report = run_match({
            "candidate": {"verified_skills": ["Python"]},
            "job": {"title": "Engineer", "company": "Synthetic Co", "required_skills": ["python"]},
        })
        self.assertEqual(report["skill_match_score"], 100)
        with self.assertRaises(ValueError):
            run_match({"candidate": {"verified_skills": "python"}, "job": {}})


if __name__ == "__main__":
    unittest.main()
