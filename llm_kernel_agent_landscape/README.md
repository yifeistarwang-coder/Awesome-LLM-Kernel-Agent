# LLM-driven Kernel Engineering Landscape Maintainer

This toolkit builds the three **LLM Kernel Agent** swimlane diagrams for both READMEs.

```text
data/entries.yaml       ─┐
data/timeline.yaml       ├── validate → render SVG + Mermaid → sync both READMEs
data/timeline_dates.yaml ─┘
```

Edit the YAML files and regenerate the diagrams with `make all`.

## What is included

```text
.
├── data/
│   ├── entries.yaml          # canonical papers / systems
│   ├── timeline.yaml         # curated report timeline buckets
│   ├── timeline_dates.yaml   # full-timeline date overrides + external labels
│   ├── mermaid_config.yaml   # README markers & diagram titles
│   ├── categories.yaml       # taxonomy (also used by category flowchart)
│   ├── sources.yaml
│   └── changelog.yaml
├── scripts/
│   ├── validate_entries.py
│   ├── render_mermaid.py     # YAML → .mmd
│   ├── render_swimlanes.py   # YAML → desktop and mobile SVGs
│   ├── sync_readme.py        # swimlane pictures → README markers
│   ├── mermaid_lib.py
│   ├── render_landscape.py   # optional SVG export
│   ├── render_pptx.py
│   ├── render_drawio.py
│   └── fetch_candidates.py
├── figures/                  # generated SVGs and .mmd files
└── docs/
```

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
make all
```

CI runs at repo root: `.github/workflows/render-landscape.yml` (validates + syncs both READMEs on push).

The build writes English and Chinese diagrams to `figures/` and updates both READMEs. Commit the generated `landscape_swimlanes*.svg` files together with any data changes.

The original Mermaid exports remain available separately in `figures/`.

```text
figures/landscape_timeline_report.en.mmd
figures/landscape_timeline_report.zh.mmd
figures/landscape_timeline_full.en.mmd
figures/landscape_timeline_full.zh.mmd
figures/landscape_category_map.en.mmd
figures/landscape_category_map.zh.mmd
```

## README languages

| File | Language |
|:-----|:---------|
| `../README.md` | English (default) |
| `../README.zh-CN.md` | Chinese |

Locale strings: `data/readme_locale.yaml`. Timeline titles: `data/mermaid_config.yaml`.

## Common commands

| Command | Action |
|:--------|:-------|
| `make validate` | Check entries + timeline references |
| `make mermaid` | Regenerate `.mmd` only |
| `make swimlanes` | Regenerate all three swimlane views for both languages and screen sizes |
| `make sync-readme` | Rebuild the diagrams and update both READMEs |
| `make all` | Validate, translate the README and sync all diagrams |
| `make svg` | Optional legacy SVG landscape |

## How to add a new paper

**1. Add to `data/entries.yaml`:**

```yaml
- id: new_kernel_agent
  name: NewKernelAgent
  year: 2026
  period: "2026+"
  category: Agent4Kernel
  subcategory: "Profiling-guided agent"
  backends: [CUDA, Triton]
  method_tags: [agent, profiling]
  source: awesome_llm_kernel_agent
  affiliation_short: "Your Lab · University"
  display_priority: 2
  show_in_report: false
  show_in_full: true
  timeline_date: "2026-06"   # optional; overrides timeline_dates.yaml
```

**2. (Optional) Add to curated timeline — `data/timeline.yaml`:**

```yaml
  - date: "2026-06"
    items:
      - id: new_kernel_agent
```

**3. (Optional) Set full-timeline date — `data/timeline_dates.yaml`:**

```yaml
overrides:
  new_kernel_agent: "2026-06"
```

**4. Regenerate:**

```bash
make all
```

## Map views

Each horizontal lane represents one research area. Read the monthly groups from left to right, continuing on the next line. Both timelines keep free-form labels in the **Other studies** lane. The category map lists the projects and their technical descriptions alphabetically within each area.

| View | Source | README location |
|:-----|:-------|:----------------|
| **Selected milestones** | `timeline.yaml` and categories from `entries.yaml` | Open by default |
| **Full timeline** | `entries.yaml` with `show_in_full: true`, plus dates and external studies from `timeline_dates.yaml` | Collapsible |
| **Category map** | `entries.yaml` with `show_in_full: true` and `categories.yaml` | Collapsible |

The compact SVGs use fewer columns and retain all entries. Select any diagram to open the full-size file.

## Optional candidate fetching

```bash
python scripts/fetch_candidates.py
```

Writes `data/candidates.yaml` for manual review only.
