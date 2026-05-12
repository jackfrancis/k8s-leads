"""CLI entry points for k8s-leads."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import click

from k8s_leads.extract import SnapshotError, build_snapshot
from k8s_leads.repo import DEFAULT_CACHE_DIR, Repo
from k8s_leads.snapshots import DEFAULT_START, Quarter, quarters_between, today
from k8s_leads.viz import load_snapshots, render_chart

DEFAULT_DATA_DIR = Path("data")
DEFAULT_OUTPUT = Path("output/sigs-by-company.html")


def _parse_date(ctx, param, value):
    if value is None:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as e:
        raise click.BadParameter(f"expected YYYY-MM-DD, got {value!r}") from e


@click.group()
@click.version_option()
def main() -> None:
    """Visualize Kubernetes Community leadership by company over time."""


@main.command()
@click.option(
    "--cache-dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=DEFAULT_CACHE_DIR,
    show_default=True,
    help="Where to clone kubernetes/community.",
)
@click.option("--no-fetch", is_flag=True, help="Don't `git fetch` if the clone exists.")
def fetch(cache_dir: Path, no_fetch: bool) -> None:
    """Clone or update kubernetes/community."""
    repo = Repo(path=cache_dir)
    repo.ensure(fetch=not no_fetch)
    click.echo(f"Repo ready at {cache_dir}")


@main.command()
@click.option(
    "--cache-dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=DEFAULT_CACHE_DIR,
    show_default=True,
)
@click.option(
    "--start",
    callback=_parse_date,
    default=DEFAULT_START.isoformat(),
    show_default=True,
    help="Earliest snapshot date (YYYY-MM-DD).",
)
@click.option(
    "--end",
    callback=_parse_date,
    default=None,
    help="Latest snapshot date (YYYY-MM-DD). Defaults to today.",
)
@click.option(
    "--out",
    type=click.Path(file_okay=False, path_type=Path),
    default=DEFAULT_DATA_DIR,
    show_default=True,
    help="Directory to write per-quarter YAML files into.",
)
def snapshot(cache_dir: Path, start: date, end: date | None, out: Path) -> None:
    """Produce one YAML file per quarter in OUT."""
    repo = Repo(path=cache_dir)
    if not (cache_dir / ".git").exists():
        click.secho(
            f"Repo not found at {cache_dir}. Run `k8s-leads fetch` first.",
            fg="red",
            err=True,
        )
        sys.exit(2)

    end = end or today()
    quarters: list[Quarter] = quarters_between(start, end)
    if not quarters:
        click.secho("No quarters in the requested range.", fg="yellow", err=True)
        sys.exit(1)

    out.mkdir(parents=True, exist_ok=True)
    written = 0
    for q in quarters:
        try:
            snap = build_snapshot(repo, q)
        except SnapshotError as e:
            click.secho(f"  {q.label}: SKIPPED ({e})", fg="yellow", err=True)
            continue
        if snap is None:
            click.secho(f"  {q.label}: no commit on/before {q.end_date}", fg="yellow")
            continue
        path = out / f"{q.label.replace('*', '-current')}.yaml"
        path.write_text(snap.to_yaml())
        n_sigs = len(snap.sigs)
        n_chairs = sum(len(s.chairs) for s in snap.sigs)
        click.echo(
            f"  {q.label}: {snap.commit[:8]} ({snap.commit_date})  "
            f"sigs={n_sigs}  chairs={n_chairs}  -> {path}"
        )
        written += 1
    click.echo(f"Wrote {written} snapshot file(s) to {out}")


@main.command()
@click.option(
    "--data",
    "data_dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=DEFAULT_DATA_DIR,
    show_default=True,
)
@click.option(
    "--out",
    type=click.Path(dir_okay=False, path_type=Path),
    default=DEFAULT_OUTPUT,
    show_default=True,
)
@click.option(
    "--top-n",
    type=int,
    default=10,
    show_default=True,
    help="Show this many companies by default in the chart legend.",
)
def viz(data_dir: Path, out: Path, top_n: int) -> None:
    """Build the interactive HTML chart from the per-quarter YAML files."""
    snapshots = load_snapshots(data_dir)
    if not snapshots:
        click.secho(
            f"No *.yaml files found under {data_dir}. Run `k8s-leads snapshot` first.",
            fg="red",
            err=True,
        )
        sys.exit(2)
    render_chart(snapshots, out, top_n_visible=top_n)
    click.echo(f"Wrote {out}  ({len(snapshots)} snapshots)")


@main.command()
@click.option(
    "--cache-dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=DEFAULT_CACHE_DIR,
    show_default=True,
)
@click.option(
    "--data",
    "data_dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=DEFAULT_DATA_DIR,
    show_default=True,
)
@click.option(
    "--out",
    type=click.Path(dir_okay=False, path_type=Path),
    default=DEFAULT_OUTPUT,
    show_default=True,
)
@click.option(
    "--start",
    callback=_parse_date,
    default=DEFAULT_START.isoformat(),
    show_default=True,
)
@click.option("--end", callback=_parse_date, default=None)
@click.option("--no-fetch", is_flag=True, help="Skip `git fetch` if clone exists.")
@click.option("--top-n", type=int, default=10, show_default=True)
@click.pass_context
def run(
    ctx: click.Context,
    cache_dir: Path,
    data_dir: Path,
    out: Path,
    start: date,
    end: date | None,
    no_fetch: bool,
    top_n: int,
) -> None:
    """Fetch + snapshot + viz, end-to-end."""
    ctx.invoke(fetch, cache_dir=cache_dir, no_fetch=no_fetch)
    ctx.invoke(snapshot, cache_dir=cache_dir, start=start, end=end, out=data_dir)
    ctx.invoke(viz, data_dir=data_dir, out=out, top_n=top_n)


if __name__ == "__main__":  # pragma: no cover
    main()
