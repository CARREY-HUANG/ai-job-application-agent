# AI Job Application Agent

A candidate-controlled portfolio project for evidence-based job matching, resume tailoring and application tracking.

## Current implementation

A small, dependency-free Python 3.11+ matching engine compares structured job requirements with a candidate's **verified** skills. It normalizes explicit technology aliases, highlights matched and missing requirements, and calculates an explainable skill-overlap score. Required skills carry 80% weight and preferred skills 20% if both categories exist; an absent category gets no weight. Missing job requirements yield an unscored result.

This is not a prediction of interview probability or a decision about eligibility. It does not infer proficiency, invent work history, or automatically submit applications.

The local ingestion module accepts user-supplied posting observations from JSON and groups exact identities using source-scoped IDs or conservatively canonicalized URLs. It preserves every observation and flags normalized company/title/location matches across distinct groups for human review rather than silently merging them. It performs no network requests and does not store or submit applications.

## Quick start

```bash
python -m job_agent examples/demo.json
python -m job_agent.ingest examples/ingest.json
python -m unittest discover -s tests -v
```

The example is intentionally synthetic. Use a local JSON file with the same structure for your own skills and a real job description, and keep it outside the public repository (e.g. `private/match.json`).

### Import contract

The input is a JSON array (up to 1,000 observations / 2 MB). Each observation has `source`, optional `source_id`, `url`, `company`, `title`, and `location`. Keep real files under `private/`. The report retains original observations, counts exact duplicates, flags conflicting identity metadata, and identifies possible duplicates by normalized company/title/location. The example produces three observations, two groups, one exact duplicate and one possible-duplicate cluster. Source IDs must be stable posting IDs, not account IDs. Only known tracking query keys are removed; job ID query parameters are retained. Results are batch-local: persistence and human confirmation are not implemented yet.

## Roadmap

1. **Matching foundations** — deterministic structured matching and tests (implemented in the first PR).
2. **Job ingestion** — local JSON import, source provenance and exact/possible duplicate detection (implemented); supported alert integrations remain future work.
3. **Application tracking** — persistent local storage, status transitions and duplicate prevention.
4. **Resume tailoring** — retrieval from verified evidence, structured LLM output, validation against source facts; never fabricate skills or experience.
5. **API and UI** — FastAPI, review dashboard, exportable application drafts and human approval.
6. **Hardening** — integration tests, CI, privacy checks and evaluation with synthetic examples.

## Development and privacy

This project is developed with AI assistance, through reviewable pull requests. The human maintainer reviews and merges code. New PRs should include a meaningful functional change, relevant tests, and an explanation of limitations. Application submission remains human-controlled; no scraping or unauthorized automated applications. Do not commit real resumes, contact information, credentials, or live application data.

The skill score describes only overlap with explicit requirements. It must not be used as an employment decision about a person. See the example for the input contract.
