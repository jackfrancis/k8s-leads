"""Data model for a SIG-leadership snapshot."""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import date
from typing import Iterable

import yaml

UNKNOWN_COMPANY = "Unknown"


@dataclass(frozen=True)
class Chair:
    name: str
    github: str
    company: str  # never empty; "Unknown" if missing in source


@dataclass
class Sig:
    dir: str  # e.g. "sig-network"
    name: str  # e.g. "Network"
    chairs: list[Chair] = field(default_factory=list)


@dataclass
class Snapshot:
    quarter: str  # e.g. "2024-Q1"
    target_date: date  # the quarter-end date we asked for
    commit: str  # full SHA
    commit_date: date  # actual author/commit date of the resolved SHA
    sigs: list[Sig] = field(default_factory=list)

    def to_yaml(self) -> str:
        """Serialize to a deterministic YAML document."""
        doc = {
            "snapshot": {
                "quarter": self.quarter,
                "target_date": self.target_date.isoformat(),
                "commit": self.commit,
                "commit_date": self.commit_date.isoformat(),
            },
            "sigs": [
                {
                    "dir": s.dir,
                    "name": s.name,
                    "chairs": [asdict(c) for c in s.chairs],
                }
                for s in self.sigs
            ],
        }
        return yaml.safe_dump(doc, sort_keys=False, allow_unicode=True)

    @classmethod
    def from_yaml(cls, text: str) -> "Snapshot":
        doc = yaml.safe_load(text)
        meta = doc["snapshot"]
        sigs = [
            Sig(
                dir=s["dir"],
                name=s["name"],
                chairs=[Chair(**c) for c in s.get("chairs") or []],
            )
            for s in doc.get("sigs") or []
        ]
        return cls(
            quarter=meta["quarter"],
            target_date=date.fromisoformat(meta["target_date"]),
            commit=meta["commit"],
            commit_date=date.fromisoformat(meta["commit_date"]),
            sigs=sigs,
        )


def companies_with_sig_chair(snapshot: Snapshot) -> dict[str, int]:
    """For a snapshot, return {company: # of distinct SIGs with at least 1 chair from that company}."""
    counts: dict[str, int] = {}
    for sig in snapshot.sigs:
        seen: set[str] = set()
        for chair in sig.chairs:
            company = chair.company or UNKNOWN_COMPANY
            if company in seen:
                continue
            seen.add(company)
            counts[company] = counts.get(company, 0) + 1
    return counts


def all_companies(snapshots: Iterable[Snapshot]) -> set[str]:
    out: set[str] = set()
    for s in snapshots:
        for sig in s.sigs:
            for c in sig.chairs:
                out.add(c.company or UNKNOWN_COMPANY)
    return out
