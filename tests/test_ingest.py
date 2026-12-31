import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from job_agent.ingest import canonical_url, ingest


def ad(**overrides):
    return {"source": "Example Board", "source_id": "X123", "url": "https://example.com/jobs?jk=X123",
            "company": "Example Ltd", "title": "Junior Engineer", "location": "Example City", **overrides}


class IngestTests(unittest.TestCase):
    def test_removes_tracking_but_keeps_identifier(self):
        self.assertEqual(canonical_url("https://EXAMPLE.com:443/jobs?jk=A&utm_source=test#top"),
                         "https://example.com/jobs?jk=A")
        self.assertNotEqual(canonical_url("https://example.com/jobs?jk=A"), canonical_url("https://example.com/jobs?jk=B"))

    def test_preserves_repeated_query_value_order(self):
        self.assertEqual(canonical_url("https://example.com/?a=2&a=1"), "https://example.com/?a=2&a=1")

    def test_source_id_and_url_grouping_preserves_provenance(self):
        result = ingest([ad(), ad(url="https://example.com/changed"),
                         ad(source="Other Board", source_id="Q1", url="https://example.com/changed?utm_source=demo")])
        self.assertEqual(result["group_count"], 1)
        self.assertEqual(result["exact_duplicates"], 2)
        self.assertEqual(len(result["groups"][0]["observations"]), 3)

    def test_two_existing_groups_join_when_bridge_arrives(self):
        data = [ad(), ad(source_id="X456", url="https://example.com/second"),
                ad(source_id="X123", url="https://example.com/second")]
        self.assertEqual(ingest(data)["group_count"], 1)

    def test_cross_platform_fingerprint_requires_review(self):
        result = ingest([ad(), ad(source="Other Board", source_id="X123", url="https://other.example/jobs/5",
                                  company="  EXAMPLE  LTD ", title="Junior  Engineer")])
        self.assertEqual(result["group_count"], 2)
        self.assertEqual(result["possible_duplicates"][0]["group_ids"], [1, 2])

    def test_same_id_is_scoped_to_source(self):
        result = ingest([ad(), ad(source="Other Board", url="https://other.example/jobs/5", title="Data Engineer")])
        self.assertEqual(result["group_count"], 2)
        self.assertFalse(result["possible_duplicates"])

    def test_exact_identity_conflict_flagged(self):
        result = ingest([ad(), ad(title="Unrelated title")])
        self.assertTrue(result["groups"][0]["identity_conflict"])

    def test_invalid_urls_and_fields(self):
        for url in ("file:///tmp/test", "https://user:pass@example.com/", "https://example.com:bad/", "https://exa mple.com/"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                ingest([ad(url=url)])
        with self.assertRaises(ValueError):
            ingest([ad(title=" ")])
        with self.assertRaises(ValueError):
            ingest([ad(unexpected=True)])
        with self.assertRaises(ValueError):
            ingest([ad(source_id=42)])

    def test_empty_and_count_limit(self):
        self.assertEqual(ingest([])["group_count"], 0)
        with self.assertRaises(ValueError):
            ingest([ad()] * 1001)

    def test_cli_valid_and_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "example.json"
            path.write_text(json.dumps([ad()]), encoding="utf-8")
            cmd = [sys.executable, "-m", "job_agent.ingest", str(path)]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(result.stdout)["group_count"], 1)
            path.write_text("{broken", encoding="utf-8")
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Import error:", result.stderr)


if __name__ == "__main__":
    unittest.main()
