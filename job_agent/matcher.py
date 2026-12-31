"""Explainable matching from explicit, structured skill lists.

The candidate supplies the skills they can substantiate. The matcher never
infers qualifications from a job ad or uses demographic attributes.
"""
from dataclasses import dataclass
import re
from typing import Iterable

_ALIASES = {
    "postgres": "postgresql",
    "postgres sql": "postgresql",
    "js": "javascript",
    "ts": "typescript",
    "nodejs": "node.js",
    "node js": "node.js",
    "springboot": "spring boot",
    "rest api": "rest apis",
    "retrieval augmented generation": "rag",
    "retrieval-augmented generation": "rag",
    "large language models": "llms",
    "large language model": "llms",
    "llm": "llms",
}


def normalize_skill(value: str) -> str:
    """Canonicalize spelling, case, and explicit aliases. No fuzzy matches."""
    if not isinstance(value, str):
        raise ValueError("A skill must be a string")
    value = re.sub(r"\s+", " ", value.strip().casefold())
    if not value:
        raise ValueError("A skill must not be empty")
    return _ALIASES.get(value, value)


def _skills(values: Iterable[str]) -> frozenset[str]:
    if isinstance(values, str):
        raise ValueError("Skills must be supplied as a collection, not a string")
    return frozenset(normalize_skill(value) for value in values)


@dataclass(frozen=True)
class CandidateProfile:
    verified_skills: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "verified_skills", tuple(sorted(_skills(self.verified_skills))))


@dataclass(frozen=True)
class JobPosting:
    title: str
    company: str
    required_skills: tuple[str, ...] = ()
    preferred_skills: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field in ("title", "company"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
            object.__setattr__(self, field, value.strip())
        required = _skills(self.required_skills)
        preferred = _skills(self.preferred_skills) - required
        object.__setattr__(self, "required_skills", tuple(sorted(required)))
        object.__setattr__(self, "preferred_skills", tuple(sorted(preferred)))


@dataclass(frozen=True)
class MatchResult:
    title: str
    company: str
    skill_match_score: float | None
    matched_required: tuple[str, ...]
    missing_required: tuple[str, ...]
    matched_preferred: tuple[str, ...]
    missing_preferred: tuple[str, ...]
    explanation: str


def match_job(profile: CandidateProfile, posting: JobPosting) -> MatchResult:
    """Score explicit skill overlap, not employment eligibility or suitability.

    Required skills receive 80% weight and preferred skills 20%. If one
    category is empty, the other supplies the full score. No requirements
    means no score; duplicate skills never inflate a score.
    """
    have = set(profile.verified_skills)
    required = set(posting.required_skills)
    preferred = set(posting.preferred_skills)

    matched_required = required & have
    matched_preferred = preferred & have
    if not required and not preferred:
        score = None
        explanation = "No explicit skills were provided; review the job description manually."
    else:
        required_coverage = len(matched_required) / len(required) if required else 0
        preferred_coverage = len(matched_preferred) / len(preferred) if preferred else 0
        if required and preferred:
            score = 100 * (0.8 * required_coverage + 0.2 * preferred_coverage)
        elif required:
            score = 100 * required_coverage
        else:
            score = 100 * preferred_coverage
        score = round(score, 1)
        explanation = (
            f"Matched {len(matched_required)}/{len(required)} required and "
            f"{len(matched_preferred)}/{len(preferred)} preferred skills. "
            "Missing skills are gaps to investigate, not claims to add to a resume."
        )
    return MatchResult(
        title=posting.title,
        company=posting.company,
        skill_match_score=score,
        matched_required=tuple(sorted(matched_required)),
        missing_required=tuple(sorted(required - have)),
        matched_preferred=tuple(sorted(matched_preferred)),
        missing_preferred=tuple(sorted(preferred - have)),
        explanation=explanation,
    )
