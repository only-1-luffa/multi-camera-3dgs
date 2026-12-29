"""Replay the archived source-side scheduling rule from scalar evidence."""

import argparse
import csv
from itertools import groupby
import json
import math

from .temporal_rule import schedule


def summarize(active):
    return {
        "active_frames": sum(active),
        "switches": sum(a != b for a, b in zip(active, active[1:])),
        "single_frame_pulses": sum(
            enabled and sum(1 for _ in group) == 1 for enabled, group in groupby(active)
        ),
    }


def verify(path):
    with open(path, newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if not rows or any(int(row["frame"]) != frame for frame, row in enumerate(rows)):
        raise ValueError("expected a non-empty sequence of consecutive zero-based frames")
    weights, reasons = schedule(
        [int(row["supporting_views"]) for row in rows],
        [row["trusted"] == "1" for row in rows],
        confirmation=2,
    )
    for frame, (row, weight, reason) in enumerate(zip(rows, weights, reasons)):
        if not math.isclose(weight, float(row["scheduled_strength"]), rel_tol=0, abs_tol=1e-9):
            raise ValueError(f"schedule differs from the archive at frame {frame}")
        if reason != row["reason"]:
            raise ValueError(f"schedule reason differs from the archive at frame {frame}")
    return {
        "frames": len(rows),
        "framewise": summarize([row["framewise_active"] == "1" for row in rows]),
        "temporal": summarize([w > 0 for w in weights]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", help="Path to the exported scalar evidence")
    args = parser.parse_args()
    print(json.dumps(verify(args.csv), indent=2))
