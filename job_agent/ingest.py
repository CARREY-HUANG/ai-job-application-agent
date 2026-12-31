"""Import manually supplied job observations; never fetch or submit jobs."""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import sys
import unicodedata
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

MAX_BYTES = 2_000_000
MAX_OBSERVATIONS = 1000
TRACKING_KEYS = {"trackingid", "refid", "trk", "gclid", "fbclid"}
FIELDS = {"source", "source_id", "url", "company", "title", "location"}


def _text(value: object, field: str, *, optional: bool = False) -> str:
    if optional and value is None:
        return ""
    if not isinstance(value, str) or not value.strip() or len(value) > 2048:
        raise ValueError(f"{field} must be a non-empty string of at most 2048 characters")
    return value.strip()


def _normalized(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def canonical_url(value: str) -> str:
    """Normalize only conservative URL components; keep job-identifying query keys."""
    if not isinstance(value, str) or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError("url must not contain whitespace or control characters")
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        raise ValueError("url must be a valid HTTP(S) URL") from None
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("url must be a public HTTP(S) posting URL without credentials")
    host = parsed.hostname.lower()
    if ":" in host:
        host = f"[{host}]"
    if port is not None and (parsed.scheme, port) not in {("http", 80), ("https", 443)}:
        host += f":{port}"
    # Keep query order and repeated values: some servers assign them meaning.
    query = [(key, val) for key, val in parse_qsl(parsed.query, keep_blank_values=True)
             if key.casefold() not in TRACKING_KEYS and not key.casefold().startswith("utm_")]
    return urlunsplit((parsed.scheme, host, parsed.path or "/", urlencode(query), ""))


@dataclass(frozen=True)
class Observation:
    source: str
    source_id: str
    url: str
    company: str
    title: str
    location: str

    @classmethod
    def from_json(cls, value: object) -> Observation:
        if not isinstance(value, dict) or set(value) - FIELDS:
            raise ValueError("each observation must be an object with known fields only")
        url = _text(value.get("url"), "url")
        canonical_url(url)
        return cls(
            _text(value.get("source"), "source"),
            _text(value.get("source_id"), "source_id", optional=True),
            url,
            _text(value.get("company"), "company"),
            _text(value.get("title"), "title"),
            _text(value.get("location"), "location"),
        )

    def keys(self) -> tuple[tuple[str, ...], ...]:
        keys = [("url", canonical_url(self.url))]
        if self.source_id:
            # Platform-specific IDs are opaque and case-sensitive.
            keys.append(("source_id", _normalized(self.source), self.source_id))
        return tuple(keys)

    def fingerprint(self) -> tuple[str, str, str]:
        return tuple(_normalized(v) for v in (self.company, self.title, self.location))


def ingest(data: object) -> dict:
    """Group definite matches; flag cross-platform lookalikes for human review."""
    if not isinstance(data, list) or len(data) > MAX_OBSERVATIONS:
        raise ValueError(f"input must be a JSON array with at most {MAX_OBSERVATIONS} observations")
    observations = [Observation.from_json(value) for value in data]
    parent = list(range(len(observations)))

    def root(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    first_seen: dict[tuple[str, ...], int] = {}
    for index, obs in enumerate(observations):
        for key in obs.keys():
            previous = first_seen.setdefault(key, index)
            a, b = root(index), root(previous)
            if a != b:
                parent[max(a, b)] = min(a, b)

    grouped: dict[int, list[Observation]] = {}
    for index, obs in enumerate(observations):
        grouped.setdefault(root(index), []).append(obs)

    groups = []
    fingerprints: dict[tuple[str, str, str], list[int]] = {}
    for group_id, items in enumerate(grouped.values(), 1):
        distinct_fingerprints = list(dict.fromkeys(item.fingerprint() for item in items))
        groups.append({"group_id": group_id, "observations": [asdict(item) for item in items],
                       "identity_conflict": len(distinct_fingerprints) > 1})
        for fingerprint in distinct_fingerprints:
            fingerprints.setdefault(fingerprint, []).append(group_id)
    possible = [{"fingerprint": list(fp), "group_ids": ids}
                for fp, ids in fingerprints.items() if len(ids) > 1]
    return {"observation_count": len(observations), "group_count": len(groups),
            "exact_duplicates": len(observations) - len(groups),
            "groups": groups, "possible_duplicates": possible}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Local JSON array; keep real job data outside the repository")
    args = parser.parse_args(argv)
    try:
        with args.input.open("rb") as handle:
            payload = handle.read(MAX_BYTES + 1)
        if len(payload) > MAX_BYTES:
            raise ValueError(f"input exceeds {MAX_BYTES} bytes")
        result = ingest(json.loads(payload.decode("utf-8")))
    except (OSError, ValueError, UnicodeError) as error:
        print(f"Import error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
