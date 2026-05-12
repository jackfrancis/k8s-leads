"""Tests for parsing sigs.yaml and computing per-company SIG counts."""

from datetime import date
from pathlib import Path

import yaml

from k8s_leads.extract import parse_sigs_yaml
from k8s_leads.model import (
    UNKNOWN_COMPANY,
    Chair,
    Sig,
    Snapshot,
    companies_with_sig_chair,
)

FIXTURE = Path(__file__).parent / "fixtures" / "sigs.yaml"


def test_parse_sigs_yaml_extracts_chairs_only():
    sigs = parse_sigs_yaml(FIXTURE.read_text())
    by_dir = {s.dir: s for s in sigs}

    # Only entries under `sigs:` are returned (workinggroups ignored).
    assert set(by_dir) == {"sig-network", "sig-azure", "sig-mystery", "sig-no-chairs"}

    # Tech leads are NOT included as chairs.
    assert all(c.github != "aojea" for c in by_dir["sig-network"].chairs)

    # All chairs from sig-network are present.
    chairs = {c.github: c for c in by_dir["sig-network"].chairs}
    assert set(chairs) == {"bowei", "thockin", "mikezappa87"}
    assert chairs["bowei"].company == "Google"
    assert chairs["mikezappa87"].company == "Microsoft"


def test_parse_sigs_yaml_unknown_company_for_missing_field():
    sigs = parse_sigs_yaml(FIXTURE.read_text())
    by_dir = {s.dir: s for s in sigs}
    chair = by_dir["sig-mystery"].chairs[0]
    assert chair.company == UNKNOWN_COMPANY


def test_parse_sigs_yaml_handles_sig_with_no_chairs():
    sigs = parse_sigs_yaml(FIXTURE.read_text())
    by_dir = {s.dir: s for s in sigs}
    assert by_dir["sig-no-chairs"].chairs == []


def test_companies_with_sig_chair_counts_distinct_sigs_per_company():
    sigs = parse_sigs_yaml(FIXTURE.read_text())
    snap = Snapshot(
        quarter="2024-Q1",
        target_date=date(2024, 3, 31),
        commit="deadbeef",
        commit_date=date(2024, 3, 30),
        sigs=sigs,
    )
    counts = companies_with_sig_chair(snap)

    # Google: only sig-network (Bowei + Tim) -> 1 SIG, not 2 (deduped per SIG)
    assert counts["Google"] == 1
    # Microsoft: sig-network (mikezappa87) + sig-azure (someone) -> 2 SIGs
    assert counts["Microsoft"] == 2
    # Unknown: sig-mystery
    assert counts["Unknown"] == 1
    # Acme is in tech_leads only; should NOT appear
    assert "Acme" not in counts


def test_snapshot_yaml_round_trip():
    snap = Snapshot(
        quarter="2024-Q1",
        target_date=date(2024, 3, 31),
        commit="abc123",
        commit_date=date(2024, 3, 29),
        sigs=[
            Sig(
                dir="sig-network",
                name="Network",
                chairs=[Chair(name="Tim", github="thockin", company="Google")],
            )
        ],
    )
    text = snap.to_yaml()
    # Sanity: it's parseable yaml
    yaml.safe_load(text)
    restored = Snapshot.from_yaml(text)
    assert restored.quarter == snap.quarter
    assert restored.commit == snap.commit
    assert restored.target_date == snap.target_date
    assert restored.sigs[0].chairs[0].company == "Google"
