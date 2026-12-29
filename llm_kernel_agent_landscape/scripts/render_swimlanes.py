#!/usr/bin/env python3
"""Render the bilingual README swimlanes from the full timeline's dated entries."""
from __future__ import annotations

from collections import defaultdict
from html import escape
from pathlib import Path

from mermaid_lib import entry_label, load_landscape_data, resolve_entry_date

OUT = Path(__file__).resolve().parents[1] / "figures"

# Icons share a 32 × 32 coordinate system.
ICONS = {
    "LLM4Kernel": "M2 9l14-7 14 7-14 7z M2 16l14 7 14-7 M2 23l14 7 14-7",
    "Agent4Kernel": (
        "M5 3h8v8H5z M19 21h8v8h-8z M5 21h8v8H5z "
        "M9 11v10 M9 14h10q4 0 4 4v3"
    ),
    "Datasets": (
        "M4 7a12 5 0 1 0 24 0a12 5 0 1 0-24 0v18a12 5 0 0 0 24 0V7 "
        "M4 16a12 5 0 0 0 24 0"
    ),
    "Benchmarks": (
        "M5 26a14 14 0 1 1 22 0H5z M16 19l7-8 M16 8v2 M7 17h2 M23 17h2 "
        "M8.5 10.5l1.5 1.5 M14 19a2 2 0 1 0 4 0a2 2 0 1 0-4 0"
    ),
    "Systems / Platforms": (
        "M6 6h20v20H6z M11 11h10v10H11z M11 2v4m5 0V2m5 0v4 "
        "M11 26v4m5 0v-4m5 0v4 M2 11h4m0 5H2m0 5h4 M26 11h4m0 5h-4m0 5h4"
    ),
}


def group_entries(data):
    """Keep early years together and split the busier years into half-years."""
    dates = data["timeline_dates"]
    cells = defaultdict(list)
    periods = set()
    for entry in data["entries"]:
        if not entry.get("show_in_full", True):
            continue
        date = resolve_entry_date(entry, dates.get("period_defaults", {}), dates.get("overrides", {}))
        year, month = map(int, date.split("-"))
        period = (year, 0 if year < 2025 else (1 if month <= 6 else 2))
        periods.add(period)
        cells[entry["category"], period].append((date, entry))
    if not periods:
        raise ValueError("At least one entry must be visible on the full timeline")
    return sorted(periods), cells


def examples(items, curated):
    """Prefer curated milestones, then slide highlights. Show the pair in date order."""

    def priority(item):
        date, entry = item
        return (
            entry["id"] not in curated,
            not entry["show_in_report"],
            entry["display_priority"],
            date,
            entry["name"],
        )

    chosen = sorted(items, key=priority)[:2]
    return [entry_label(e) for _, e in sorted(chosen, key=lambda item: item[0])]


def draw_track(write, centers, groups, left, width, curated, compact):
    cy, radius = (35, 17) if compact else (37, 19)
    first = next((x for x, items in zip(centers, groups) if items), width)
    end = width - (12 if compact else 27)
    write(f'<path d="M{left} {cy}H{first}" stroke="#cfd7e2" stroke-width="1.5" stroke-dasharray="4 6"/>')
    if first < width:
        write(f'<path d="M{first} {cy}H{end}m-6 -5 6 5-6 5" fill="none" '
              'stroke="#acbdd3" stroke-width="2" stroke-linejoin="round"/>')
    for x, items in zip(centers, groups):
        if not items:
            write(f'<circle cx="{x}" cy="{cy}" r="5" fill="white" stroke="#cfd7e2" stroke-width="2"/>')
            continue
        latest = x == centers[-1]
        fill = "#3864a0" if latest else "#f1f6fc"
        ink = "white" if latest else "#30598c"
        write(f'<circle cx="{x}" cy="{cy}" r="{radius}" fill="{fill}" stroke="{fill if latest else "#c1d3e9"}" stroke-width="1.5"/>')
        write(f'<text x="{x}" y="{cy + 7}" font-size="20" font-weight="650" fill="{ink}">{len(items)}</text>')
        if not compact:
            for i, label in enumerate(examples(items, curated)):
                long_name = len(label) >= 17 or (len(label) >= 15 and label.isupper())
                fit = ' textLength="168" lengthAdjust="spacingAndGlyphs"' if long_name else ""
                write(f'<text x="{x}" y="{cy + 46 + i * 25}" font-size="18" '
                      f'fill="#374353"{fit}>{escape(label)}</text>')


def render(data, locale, compact=False):
    periods, cells = group_entries(data)
    categories = data["categories"]["categories"]
    curated = {i["id"] for b in data["timeline"]["buckets"] for i in b["items"] if "id" in i}
    zh = locale == "zh"
    left, step, header, row = (158, 74, 70, 70) if compact else (230, 190, 76, 134)
    width = left + step * len(periods) + (8 if compact else 20)
    height = header + row * len(categories)
    centers = [left + step // 2 + i * step for i in range(len(periods))]
    title = "大语言模型内核智能体研究全景" if zh else "LLM kernel agent research by period"
    unit = " 条" if zh else " entries"
    counts = {cat: sum(len(cells[cat, p]) for p in periods) for cat in categories}
    total = sum(counts.values())
    description = ("，" if zh else ", ").join(
        f'{cfg["title_zh"]} {counts[cat]} 条' if zh else f'{counts[cat]} {cfg["lane_en"].lower()}'
        for cat, cfg in categories.items()
    )
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title" aria-describedby="desc" lang="{locale}">',
        f'<title id="title">{title}</title>',
        f'<desc id="desc">{escape(description)}</desc>',
        '<g font-family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, Arial, PingFang SC, '
        'Microsoft YaHei, sans-serif" text-anchor="middle" fill="#1f2937">',
        f'<rect width="{width}" height="{height}" rx="14" fill="white"/>',
        f'<path d="M0 {header}V14Q0 0 14 0H{width - 14}Q{width} 0 {width} 14V{header}Z" fill="#f6f8fa"/>',
    ]
    write = svg.append
    write(f'<text x="{left // 2}" y="{header // 2 + 8}" font-size="24" font-weight="700">{total}{unit}</text>')
    for x, (year, half) in zip(centers, periods):
        suffix = ("上半年" if half == 1 else "下半年") if zh else f"H{half}"
        if compact and half:
            write(f'<text x="{x}" y="30" font-size="21" font-weight="700">{year}</text>')
            write(f'<text x="{x}" y="53" font-size="18" fill="#536379">{suffix}</text>')
        else:
            sub = f' <tspan fill="#536379">{suffix}</tspan>' if half else ""
            write(f'<text x="{x}" y="{header // 2 + 8}" font-size="22" font-weight="700">{year}{sub}</text>')

    for index, (category, config) in enumerate(categories.items()):
        name = escape(config["title_zh"] if zh else config["lane_en"])
        groups = [cells[category, p] for p in periods]
        count = counts[category]
        y = header + row * index
        write(f'<g transform="translate(0 {y})">')
        write(f'<path d="M0 0H{width}" stroke="#e3e8ef" stroke-width="1.5"/>')
        if not compact:
            write(f'<path d="{ICONS[category]}" transform="translate(26 {row // 2 - 18}) scale(1.12)" '
                  'fill="none" stroke="#5f7189" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>')
        label_x = 16 if compact else 80
        write(f'<text x="{label_x}" y="{row // 2 - 3}" text-anchor="start" font-size="{20 if compact else 22}" '
              f'font-weight="650">{name}</text>')
        write(f'<text x="{label_x}" y="{row // 2 + 22}" text-anchor="start" font-size="18" fill="#59697d">{count}{unit}</text>')

        draw_track(write, centers, groups, left, width, curated, compact)
        write('</g>')
    write(f'<rect x=".75" y=".75" width="{width - 1.5}" height="{height - 1.5}" rx="14" '
          'fill="none" stroke="#dce3eb" stroke-width="1.5"/>')
    write('</g></svg>')
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    data = load_landscape_data()
    OUT.mkdir(parents=True, exist_ok=True)
    for locale in ("en", "zh"):
        for size in ("", "_compact"):
            path = OUT / f"landscape_swimlanes{size}.{locale}.svg"
            path.write_text(render(data, locale, compact=bool(size)), encoding="utf-8")
            print(f"Wrote {path.name}")
