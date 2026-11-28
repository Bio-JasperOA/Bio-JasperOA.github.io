#!/usr/bin/env python3
"""Reconcile all missing or revised current-profile daily reports from a snapshot."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from radar_publish import is_current_profile


def sync(source: Path, site: Path) -> int:
    archive = json.loads((site / "data/statgen-radar.json").read_text(encoding="utf-8"))
    indexed = {entry["date"] for entry in archive}
    candidates = []
    eligible = 0
    for report in sorted(source.glob("*.md")):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", report.stem):
            continue
        if report.is_symlink() or not report.is_file():
            raise ValueError(f"Invalid source report: {report}")
        data = report.read_bytes()
        if not is_current_profile(data.decode("utf-8")):
            continue
        eligible += 1
        dest = site / "statgen-radar/reports" / report.name
        if report.stem not in indexed or not dest.is_file() or dest.read_bytes() != data:
            candidates.append(report)
    if not eligible:
        raise ValueError("There are no current-profile daily reports in the upstream snapshot")
    publisher = Path(__file__).with_name("radar_publish.py")
    for report in candidates:
        subprocess.run([sys.executable, str(publisher), str(report), str(site)], check=True)
    print(f"Synchronized {len(candidates)} Radar briefs")
    return len(candidates)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("site", type=Path)
    args = parser.parse_args()
    sync(args.source, args.site)
