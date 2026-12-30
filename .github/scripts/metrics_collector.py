"""Append project metrics to metrics/metrics.jsonl and refresh the badges.

To track something new, write a function that returns a dict[str, float] and add
it to COLLECTORS. Each key is stored as the column "<collector>_<key>".
"""

from __future__ import annotations

import csv
import json
import math
import os
import re
from datetime import UTC, datetime
from pathlib import Path
from statistics import fmean
from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from collections.abc import Callable

PRAGMA = re.compile(r"#\s*pragma[:\s]?\s*no\s*cover", re.IGNORECASE)
OUT = Path("metrics")


class Totals(TypedDict):
    """The fields used from the totals of a coverage.py JSON report."""

    num_statements: int
    missing_lines: int
    excluded_lines: int
    percent_covered: float


class Report(TypedDict):
    """The fields used from a coverage.py JSON report."""

    files: dict[str, object]
    totals: Totals


class CognitiveComplexity(TypedDict):
    """The field used from a function in a complexipy JSON report."""

    complexity: int


def collect_coverage() -> dict[str, float]:
    """Required 'poe test' and 'coverage json' has been run before"""
    report: Report = json.loads(Path("coverage.json").read_text(encoding="utf-8"))
    totals = report["totals"]
    ignored = totals["excluded_lines"]
    # num_statements leaves out the excluded lines, so add them back.
    considered = totals["num_statements"] + ignored
    sources = (Path(file).read_text(encoding="utf-8") for file in report["files"])
    return {
        "percent": round(totals["percent_covered"], 2),
        "statements": totals["num_statements"],
        "missing": totals["missing_lines"],
        "ignored": ignored,
        "ignored_percent": round(100 * ignored / max(considered, 1), 2),
        "pragmas": sum(len(PRAGMA.findall(source)) for source in sources),
    }


def summarize(name: str, values: list[int]) -> dict[str, float]:
    """The mean shows the overall trend, p90 and max show the outliers it hides."""
    ranked = sorted(values) or [0]
    return {
        f"{name}_mean": round(fmean(ranked), 2),
        f"{name}_p90": ranked[math.ceil(0.9 * len(ranked)) - 1],  # 90% of the functions are at or below this
        f"{name}_max": ranked[-1],
    }


def collect_functions() -> dict[str, float]:
    """Requires that 'lizard --csv --verbose' has written lizard.csv before"""
    with Path("lizard.csv").open(encoding="utf-8", newline="") as file:
        functions = list(csv.DictReader(file))
    return {
        "count": len(functions),
        **summarize("length", [int(function["NLOC"]) for function in functions]),  # without blank lines and comments
        **summarize("complexity", [int(function["CCN"]) for function in functions]),  # number of paths
        **summarize("parameters", [int(function["PARAM"]) for function in functions]),
    }


def collect_cognitive() -> dict[str, float]:
    """Requires that 'complexipy --output-format json' has written complexipy.json before"""
    functions: list[CognitiveComplexity] = json.loads(Path("complexipy.json").read_text(encoding="utf-8"))
    return summarize("complexity", [function["complexity"] for function in functions])  # how hard it is to read


COLLECTORS: dict[str, Callable[[], dict[str, float]]] = {
    "coverage": collect_coverage,
    "functions": collect_functions,
    "cognitive": collect_cognitive,
}


def write_badge(name: str, label: str, message: str) -> None:
    """Write a badge file in the shields.io endpoint format."""
    badge = {"schemaVersion": 1, "label": label, "message": message, "color": "blue"}
    _ = (OUT / name).write_text(json.dumps(badge) + "\n", encoding="utf-8")


def main() -> None:
    """Run all collectors and record their metrics as one history entry."""
    metrics = {f"{name}_{key}": value for name, collect in COLLECTORS.items() for key, value in collect().items()}
    entry = {
        "commit": os.environ["GITHUB_SHA"],
        "date": datetime.now(UTC).isoformat(timespec="seconds"),
        **metrics,
    }
    with (OUT / "metrics.jsonl").open("a", encoding="utf-8") as history:
        _ = history.write(json.dumps(entry) + "\n")

    ignored = metrics["coverage_ignored"]
    share = metrics["coverage_ignored_percent"]
    write_badge("badge-ignored.json", "ignored lines", f"{ignored} ({share:g}%)")
    write_badge("badge-coverage.json", "coverage", f"{metrics['coverage_percent']:g}%")


if __name__ == "__main__":
    main()
