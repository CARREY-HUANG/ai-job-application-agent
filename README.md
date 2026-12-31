# AI Job Application Agent

A candidate-controlled portfolio project for evidence-based job matching, resume tailoring and application tracking.

## Current implementation

A small, dependency-free Python 3.11+ matching engine compares structured job requirements with a candidate's **verified** skills. It normalizes explicit technology aliases, highlights matched and missing requirements, and calculates an explainable skill-overlap score. Required skills carry 80% weight and preferred skills 20% if both categories exist; an absent category gets no weight. Missing job requirements yield an unscored result.

This is not a prediction of interview probability or a decision about eligibility. It does not infer proficiency, invent work history, or automatically submit applications.

## Quick start

```bash
python -m job_agent examples/demo.json
python -m unittest discover -s tests -v
```

The example is intentionally synthetic. Use a local JSON file with the same structure for your own skills and a real job description, and keep it outside the public repository (e.g. `private/match.json`).

## Roadmap

1. **Matching foundations** — deterministic structured matching and tests (implemented in the first PR).
2. **Job ingestion** — manually supplied ads and supported job-alert sources; source provenance and deduplication.
3. **Application tracking** — persistent local storage, status transitions and duplicate prevention.
4. **Resume tailoring** — retrieval from verified evidence, structured LLM output, validation against source facts; never fabricate skills or experience.
5. **API and UI** — FastAPI, review dashboard, exportable application drafts and human approval.
6. **Hardening** — integration tests, CI, privacy checks and evaluation with synthetic examples.

## Development and privacy

This project is developed with AI assistance, through reviewable pull requests. The human maintainer reviews and merges code. New PRs should include a meaningful functional change, relevant tests, and an explanation of limitations. Application submission remains human-controlled; no scraping or unauthorized automated applications. Do not commit real resumes, contact information, credentials, or live application data.

The skill score describes only overlap with explicit requirements. It must not be used as an employment decision about a person. See the example for the input contract.
