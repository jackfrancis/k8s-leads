# k8s-leads

Visualize **Kubernetes Community leadership by company over time** — answer
questions like _"how many SIGs has Microsoft chaired at any point from 2018
to today?"_

The tool clones https://github.com/kubernetes/community, walks back through
its history quarter by quarter, parses [`sigs.yaml`](https://github.com/kubernetes/community/blob/master/sigs.yaml)
at each snapshot, and emits an interactive Plotly chart.

## Quick start

```bash
# 1. Install (Python 3.10+)
pip install -e .

# 2. Run end-to-end (clone repo + take quarterly snapshots + render chart)
k8s-leads run

# Open the result
open output/sigs-by-company.html
```

Or run each step independently:

```bash
k8s-leads fetch                 # clone/update kubernetes/community
k8s-leads snapshot              # produce data/<quarter>.yaml files
k8s-leads viz                   # render output/sigs-by-company.html
```

## What gets stored

Per-quarter YAML files, e.g. `data/2024-Q1.yaml`:

```yaml
snapshot:
  quarter: 2024-Q1
  target_date: '2024-03-31'
  commit: abc1234...
  commit_date: '2024-03-29'
sigs:
  - dir: sig-network
    name: Network
    chairs:
      - name: Bowei Du
        github: bowei
        company: Google
```

## Why 2018-03-15 as the earliest date?

`sigs.yaml` was introduced 2017-04-24 with a combined `leads:` field. The
modern `leadership.chairs` / `leadership.tech_leads` schema landed
2018-03-15. We start there to get clean, unambiguous chair data.

Pre-2018 readiness can be added later by translating the legacy `leads:`
block (treating each entry as both chair and tech lead) — see
[plan](#future-work).

## Options

```bash
k8s-leads run --help
k8s-leads snapshot --start 2020-01-01 --end 2025-12-31
k8s-leads viz --top-n 15
```

## Future work

- Working Groups, User Groups, Committees
- Tech-lead tab in the same chart
- Pre-2018-03-15 history via the legacy `leads:` schema
- Company-name aliasing (CoreOS → Red Hat, etc.)
