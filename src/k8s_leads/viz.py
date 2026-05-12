"""Generate the interactive Plotly chart from per-quarter snapshot YAML files."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import plotly.graph_objects as go

from k8s_leads.model import Snapshot, companies_with_sig_chair


def load_snapshots(data_dir: Path) -> list[Snapshot]:
    files = sorted(data_dir.glob("*.yaml"))
    snaps = [Snapshot.from_yaml(p.read_text()) for p in files]
    snaps.sort(key=lambda s: s.target_date)
    return snaps


def build_company_matrix(
    snapshots: list[Snapshot],
) -> tuple[list[str], list[str], dict[str, list[int]]]:
    """Return (quarter_labels, company_names_sorted, {company: counts_per_quarter})."""
    quarter_labels = [s.quarter for s in snapshots]
    matrix: dict[str, list[int]] = defaultdict(lambda: [0] * len(snapshots))
    for i, snap in enumerate(snapshots):
        counts = companies_with_sig_chair(snap)
        for company, n in counts.items():
            matrix[company][i] = n

    # Sort companies by their max count (descending), then alphabetically as tiebreak
    companies = sorted(
        matrix.keys(),
        key=lambda c: (-max(matrix[c]), c.lower()),
    )
    return quarter_labels, companies, dict(matrix)


def render_chart(
    snapshots: list[Snapshot],
    out_path: Path,
    top_n_visible: int = 10,
) -> None:
    """Render the interactive HTML chart.

    All companies are present in the legend; the top-N (by peak chair count)
    are visible by default, the rest start hidden but can be toggled on.
    """
    if not snapshots:
        raise ValueError("no snapshots to plot")

    quarters, companies, matrix = build_company_matrix(snapshots)

    fig = go.Figure()
    for rank, company in enumerate(companies):
        visible: bool | str = True if rank < top_n_visible else "legendonly"
        fig.add_trace(
            go.Scatter(
                x=quarters,
                y=matrix[company],
                mode="lines+markers",
                name=company,
                visible=visible,
                hovertemplate=(
                    "<b>%{fullData.name}</b><br>"
                    "Quarter: %{x}<br>"
                    "SIGs with at least 1 chair: %{y}<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        title=(
            "Kubernetes SIGs with at least one Chair per company, by quarter<br>"
            f"<sub>{len(quarters)} quarterly snapshots from "
            f"{snapshots[0].target_date} to {snapshots[-1].target_date} "
            f"(source: kubernetes/community sigs.yaml)</sub>"
        ),
        xaxis_title="Quarter",
        yaxis_title="# SIGs with ≥1 Chair from company",
        yaxis=dict(rangemode="tozero", dtick=1),
        hovermode="x unified",
        legend_title="Company (click to toggle)",
        template="plotly_white",
        height=650,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(str(out_path), include_plotlyjs="cdn")
