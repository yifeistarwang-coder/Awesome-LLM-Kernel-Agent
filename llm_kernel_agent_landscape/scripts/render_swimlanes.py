#!/usr/bin/env python3
"""Render the three README maps as horizontal swimlanes, without sampling entries."""
from __future__ import annotations

from collections import defaultdict
from html import escape
from math import ceil
from pathlib import Path

from mermaid_lib import (
    build_entries_by_id, entry_label, load_landscape_data, resolve_entry_date,
    resolve_item_label, sanitize_mermaid_text,
)

OUT = Path(__file__).resolve().parents[1] / "figures"

# Icons share a 32 × 32 coordinate system.
ICONS = {
    "external": "M6 3h14l6 6v20H6z M19 3v7h7 M11 16h10 M11 22h8",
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


def maps(data):
    """Keep the curated dates independent of full-timeline date overrides."""
    entries = build_entries_by_id(data["entries"])
    categories = data["categories"]["categories"]
    report = {key: defaultdict(list) for key in [*categories, "external"]}
    full = {key: defaultdict(list) for key in report}
    include = data["config"]["category_map"].get("include_categories") or categories
    catalog = {key: [] for key in include}

    for bucket in data["timeline"]["buckets"]:
        for item in bucket["items"]:
            key = entries[item["id"]]["category"] if "id" in item else "external"
            report[key][bucket["date"]].append(resolve_item_label(item, entries))

    dates = data["timeline_dates"]
    for entry in data["entries"]:
        if not entry.get("show_in_full", True):
            continue
        key, name = entry["category"], entry_label(entry)
        date = resolve_entry_date(entry, dates.get("period_defaults", {}), dates.get("overrides", {}))
        full[key][date].append(name)
        if key in catalog:
            catalog[key].append((name, sanitize_mermaid_text(entry["subcategory"])))

    if data["config"]["timelines"]["full"].get("include_external", True):
        for item in dates.get("external", []):
            full["external"][item["date"]].append(sanitize_mermaid_text(item["label"]))

    return {"report_timeline": report, "full_timeline": full, "category_map": catalog}


def wrap(label, width, size):
    """Conservative line breaks for the system fonts used by GitHub clients."""
    def length(word):
        return size * sum(
            0.31 if c in " ilI.,'ftjr" else 0.9 if c in "MWmw" else
            0.73 if c.isupper() else 0.58 if c.isascii() else 1.0
            for c in word
        )

    lines = []
    for word in label.split():
        if lines and length(lines[-1] + " " + word) <= width:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines


def date_rows(months, columns):
    """Give busy months multiple columns. Never split a month across rows."""
    if all(len(names) <= 4 for names in months.values()):
        columns = ceil(len(months) / ceil(len(months) / columns))
    rows = []
    used = 0
    for date, names in sorted(months.items()):
        span = min(columns, ceil(len(names) / 4))
        if not rows or used + span > columns:
            rows.append([])
            used = 0
        rows[-1].append((date, names, span))
        used += span
    # Balance a short final line without changing reading order.
    if len(rows) > 1 and len(rows[-1]) == 1 and len(rows[-2]) >= 3:
        if rows[-1][0][2] + rows[-2][-1][2] <= columns:
            rows[-1].insert(0, rows[-2].pop())
    return rows


class Swimlanes:
    def __init__(self, locale, compact):
        self.locale = locale
        self.compact = compact
        self.width = 520 if compact else 1100
        self.left = 0 if compact else 172
        self.columns = 2 if compact else 4
        self.body = []
        self.y = 0

    def text(self, x, y, label, size=19, color="#1f2937", weight=500):
        self.body.append(
            f'<text x="{x:g}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}">{escape(label)}</text>'
        )

    def timeline(self, months):
        for row in date_rows(months, self.columns):
            span_total = sum(span for _, _, span in row)
            step = (self.width - self.left - 20) / span_total
            x, y = self.left + 24, self.y + 16
            bottom = y
            for pos_in_row, (date, names, span) in enumerate(row):
                end = x + step * span - 28
                arrow = "m-6 -5 6 5-6 5" if pos_in_row + 1 < len(row) else ""
                self.body.append(f'<g data-date="{date}">')
                self.body.append(
                    f'<circle cx="{x:g}" cy="{y}" r="5" fill="#416fa7"/>'
                    f'<path d="M{x+99:g} {y}H{end:g}{arrow}" fill="none" '
                    'stroke="#b9c9dc" stroke-width="1.7" stroke-linejoin="round"/>'
                )
                self.text(x + 14, y + 6, date, 18, "#365f91", 650)
                group_bottom = y + 9
                for index, name in enumerate(names):
                    if index % span == 0:
                        baseline = group_bottom
                    pos = x + (index % span) * step
                    lines = wrap(name, step - 20, 19)
                    self.body.append(f'<g aria-label="{escape(name)}">')
                    for line, label in enumerate(lines):
                        self.text(pos, baseline + 26 + 24 * line, label)
                    self.body.append('</g>')
                    group_bottom = max(group_bottom, baseline + 26 + 24 * (len(lines) - 1))
                bottom = max(bottom, group_bottom)
                self.body.append('</g>')
                x += step * span
            self.y = bottom + 18

    def catalog(self, entries):
        step = (self.width - self.left - 22) / self.columns
        items = sorted(entries, key=lambda item: item[0].casefold())
        for start in range(0, len(items), self.columns):
            cards = []
            for name, note in items[start:start + self.columns]:
                title = wrap(name, step - 36, 18)
                detail = wrap(note, step - 36, 17)
                cards.append((title, detail))
            height = 26 + max(len(title) * 23 + len(detail) * 21 for title, detail in cards)
            for i, (title, detail) in enumerate(cards):
                x = self.left + 16 + step * i
                self.body.append(
                    '<g>'
                    f'<rect x="{x:g}" y="{self.y}" width="{step-10:g}" height="{height}" '
                    'rx="7" fill="#ffffff" stroke="#d7e0eb" stroke-width="1.4"/>'
                )
                y = self.y + 27
                for line in title:
                    self.text(x + 13, y, line, 18, "#244d7e", 650)
                    y += 23
                for line in detail:
                    self.text(x + 13, y + 3, line, 17, "#455568", 400)
                    y += 21
                self.body.append('</g>')
            self.y += height + 10

    def lane(self, key, name, items, catalog):
        start = self.y
        self.body.append(f'<g aria-label="{escape(name)}">')
        background = len(self.body)
        self.y += (64 if self.compact else 16)
        if catalog:
            self.catalog(items)
        else:
            self.timeline(items)
        lines = [name] if self.compact else wrap(name, self.left - 28, 21)
        self.y = max(self.y + 6, start + 88 + len(lines) * 25)
        width = self.width if self.compact else self.left
        height = 52 if self.compact else self.y - start
        self.body.insert(background,
            f'<rect x="0" y="{start}" width="{width}" height="{height}" fill="#f3f6fa"/>'
            f'<path d="M0 {start}H{self.width}" stroke="#ccd6e2" stroke-width="1.5"/>')
        icon = ICONS[key]
        self.body.append(
            f'<path d="{icon}" transform="translate(18 {start + (13 if self.compact else 21)}) scale(.8)" '
            'fill="none" stroke="#486887" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        for index, line in enumerate(lines):
            self.text(56 if self.compact else 18, start + (34 if self.compact else 75 + 25 * index),
                      line, 21, "#1b314b", 650)
        self.body.append('</g>')

    def render(self, data, view, lanes):
        locale = self.locale
        for key, items in lanes.items():
            if not items:
                continue
            if key == "external":
                title = "其他研究" if locale == "zh" else "Other studies"
            else:
                config = data["categories"]["categories"][key]
                title = config[f"title_{locale}"]
            self.lane(key, title, items, view == "category_map")

        cfg = data["config"]
        meta = cfg[view] if view == "category_map" else cfg["timelines"][view.split("_")[0]]
        title = escape(meta[f"title_{locale}"])
        w, h = self.width, self.y
        return "\n".join([
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" lang="{locale}" aria-labelledby="title">',
            f'<title id="title">{title}</title>',
            f'<rect width="{w}" height="{h}" fill="white"/>',
            '<g font-family="Arial, Helvetica, PingFang SC, Microsoft YaHei, sans-serif">',
            *self.body,
            f'<rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" fill="none" stroke="#ccd6e2" stroke-width="1.5"/>',
            '</g></svg>',
        ]) + "\n"


if __name__ == "__main__":
    data = load_landscape_data()
    OUT.mkdir(parents=True, exist_ok=True)
    for view, lanes in maps(data).items():
        for locale in ("en", "zh"):
            for size in ("", "_compact"):
                path = OUT / f"landscape_swimlanes_{view}{size}.{locale}.svg"
                svg = Swimlanes(locale, compact=bool(size)).render(data, view, lanes)
                path.write_text(svg, encoding="utf-8")
                print(f"Wrote {path.name}")
