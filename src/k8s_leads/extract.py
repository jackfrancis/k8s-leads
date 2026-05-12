"""Parse `sigs.yaml` from kubernetes/community into our normalized model."""

from __future__ import annotations

from datetime import date
from typing import Any

import yaml

from k8s_leads.model import UNKNOWN_COMPANY, Chair, Sig, Snapshot
from k8s_leads.repo import Repo
from k8s_leads.snapshots import Quarter


def _norm_company(raw: Any) -> str:
    if raw is None:
        return UNKNOWN_COMPANY
    s = str(raw).strip()
    return s if s else UNKNOWN_COMPANY


def _scrub(text: str) -> str:
    """Make historical sigs.yaml snapshots safe for PyYAML.

    Encountered in the wild: stray TAB characters embedded inside scalar
    values (e.g. trailing the name 'Dejan Bosanac'). PyYAML refuses these.
    Replacing TABs with a single space is safe for sigs.yaml because indentation
    is always spaces in the upstream file.
    """
    return text.replace("\t", " ")


def parse_sigs_yaml(text: str) -> list[Sig]:
    """Parse the upstream sigs.yaml into normalized SIG objects.

    Only the `sigs:` section is read (working groups, user groups, and
    committees are out of scope for the MVP). Only `leadership.chairs` is
    extracted; tech leads are ignored.
    """
    doc = yaml.safe_load(_scrub(text)) or {}
    raw_sigs = doc.get("sigs") or []
    out: list[Sig] = []
    for raw in raw_sigs:
        if not isinstance(raw, dict):
            continue
        leadership = raw.get("leadership") or {}
        chairs_raw = leadership.get("chairs") or []
        chairs: list[Chair] = []
        for c in chairs_raw:
            if not isinstance(c, dict):
                continue
            chairs.append(
                Chair(
                    name=str(c.get("name") or "").strip(),
                    github=str(c.get("github") or "").strip(),
                    company=_norm_company(c.get("company")),
                )
            )
        out.append(
            Sig(
                dir=str(raw.get("dir") or "").strip(),
                name=str(raw.get("name") or "").strip(),
                chairs=chairs,
            )
        )
    return out


class SnapshotError(Exception):
    """Raised when a snapshot cannot be produced for a given quarter."""


def build_snapshot(repo: Repo, quarter: Quarter) -> Snapshot | None:
    """Resolve the quarter to a commit and produce a Snapshot.

    Returns None if no commit exists on/before the quarter end (only possible
    if the start date is earlier than the first community-repo commit).
    Raises SnapshotError if sigs.yaml exists at the resolved commit but cannot
    be parsed.
    """
    sha = repo.first_parent_sha_before(quarter.end_date.isoformat() + " 23:59:59")
    if not sha:
        return None
    commit_dt = date.fromisoformat(repo.commit_date(sha))
    text = repo.show_file(sha, "sigs.yaml")
    try:
        sigs = parse_sigs_yaml(text) if text else []
    except yaml.YAMLError as e:
        raise SnapshotError(
            f"failed to parse sigs.yaml at {sha[:8]} for {quarter.label}: {e}"
        ) from e
    return Snapshot(
        quarter=quarter.label,
        target_date=quarter.end_date,
        commit=sha,
        commit_date=commit_dt,
        sigs=sigs,
    )
