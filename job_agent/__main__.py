"""Run a local job match: python -m job_agent examples/demo.json."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from .matcher import CandidateProfile, JobPosting, match_job


def _object(value: object, name: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a JSON object")
    return value


def _skill_list(value: object, name: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError(f"{name} must be an array of strings")
    return tuple(value)


def run_match(data: object) -> dict:
    payload = _object(data, "input")
    candidate = _object(payload.get("candidate"), "candidate")
    job = _object(payload.get("job"), "job")
    profile = CandidateProfile(_skill_list(candidate.get("verified_skills"), "verified_skills"))
    posting = JobPosting(
        title=job.get("title"),
        company=job.get("company"),
        required_skills=_skill_list(job.get("required_skills", []), "required_skills"),
        preferred_skills=_skill_list(job.get("preferred_skills", []), "preferred_skills"),
    )
    return asdict(match_job(profile, posting))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare verified skills with a structured job ad.")
    parser.add_argument("input", type=Path, help="Local JSON file; do not commit real candidate data")
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        report = run_match(data)
    except (OSError, ValueError, UnicodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
