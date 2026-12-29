#!/usr/bin/env python3
"""Inject all three generated swimlane diagrams into README.md and README.zh-CN.md.

Usage:
    python scripts/sync_readme.py
"""
from __future__ import annotations

from html import escape
from pathlib import Path
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT / "scripts"))

from mermaid_lib import load_landscape_data  # noqa: E402


def swimlane_picture(view: str, locale: str, alt: str) -> str:
    base = f"{ROOT.name}/figures/landscape_swimlanes_{view}"
    full = f"{base}.{locale}.svg"
    compact = f"{base}_compact.{locale}.svg"
    for image in (full, compact):
        if not (ROOT.parent / image).is_file():
            raise FileNotFoundError(f"Run make swimlanes to generate {image}")
    return f"""<a href="{full}">
  <picture>
    <source media="(max-width: 640px)" srcset="{compact}">
    <img src="{full}" alt="{escape(alt)}" width="100%">
  </picture>
</a>"""


def replace_between(text: str, begin: str, end: str, replacement: str) -> str:
    start = text.find(begin)
    stop = text.find(end)
    if start == -1 or stop == -1 or stop < start:
        raise ValueError(f"Markers not found or out of order: {begin!r} ... {end!r}")
    stop += len(end)
    return text[:start] + begin + "\n\n" + replacement + "\n\n" + end + text[stop:]


def main() -> int:
    data = load_landscape_data()
    cfg = data["config"]
    markers = cfg["markers"]
    locales = yaml.safe_load((DATA / "readme_locale.yaml").read_text(encoding="utf-8"))

    for key, file_cfg in cfg["readme_files"].items():
        readme_path = (ROOT / file_cfg["path"]).resolve()
        locale = file_cfg["locale"]
        if not readme_path.exists():
            print(f"Skip missing {readme_path}")
            continue
        text = readme_path.read_text(encoding="utf-8")
        for view, marker in markers.items():
            picture = swimlane_picture(view, locale, locales[locale]["map_alt"][view])
            text = replace_between(text, marker["begin"], marker["end"], picture)
        readme_path.write_text(text, encoding="utf-8")
        print(f"Updated {readme_path} ({key})")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
