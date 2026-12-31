"""Candidate-controlled, evidence-based job matching."""
from .matcher import CandidateProfile, JobPosting, MatchResult, match_job

__all__ = ["CandidateProfile", "JobPosting", "MatchResult", "match_job"]
