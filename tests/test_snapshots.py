"""Tests for snapshot date enumeration."""

from datetime import date

from k8s_leads.snapshots import quarters_between


def test_quarters_between_starts_at_first_quarter_end_after_start():
    qs = quarters_between(date(2018, 3, 15), date(2018, 12, 31))
    labels = [q.label for q in qs]
    assert labels == ["2018-Q1", "2018-Q2", "2018-Q3", "2018-Q4"]
    assert qs[0].end_date == date(2018, 3, 31)
    assert qs[-1].end_date == date(2018, 12, 31)


def test_quarters_between_appends_inflight_quarter_when_end_is_partway():
    qs = quarters_between(date(2024, 1, 1), date(2024, 5, 12))
    labels = [q.label for q in qs]
    # Q1 ends 2024-03-31 (complete). May 12 is mid-Q2; expect a synthetic
    # in-flight Q2 entry whose end is the requested end date.
    assert labels == ["2024-Q1", "2024-Q2*"]
    assert qs[-1].end_date == date(2024, 5, 12)


def test_quarters_between_empty_when_end_before_start():
    assert quarters_between(date(2024, 6, 1), date(2024, 1, 1)) == []


def test_quarters_between_skips_quarters_entirely_before_start():
    # Start mid-2018 — the function should NOT emit Q1 or Q2 of 2018.
    qs = quarters_between(date(2018, 7, 1), date(2018, 12, 31))
    assert [q.label for q in qs] == ["2018-Q3", "2018-Q4"]
