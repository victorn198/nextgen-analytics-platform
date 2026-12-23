"""Stage only reviewed Pages files, preserving the public gallery URLs."""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Adding a file is a publication decision: never replace this list with a glob.
APPROVED_FILES = (
    "public-demo/index.html",
    "public-demo/business-rules.html",
    "public-demo/styles.css",
    "public-demo/app.js",
    "public-demo/account-comparison.js",
    "public-demo/data/account-health.json",
    "assets/gallery/desktop-account-health.png",
    "assets/gallery/desktop-customer-segments.png",
    "assets/gallery/desktop-home-clean.png",
    "assets/gallery/desktop-home-compact.png",
    "assets/gallery/desktop-home.png",
    "assets/gallery/desktop-order-flow-ops.png",
    "assets/gallery/desktop-predictive-outlook.png",
    "assets/gallery/desktop-product-performance.png",
    "assets/gallery/desktop-products-retention.png",
    "assets/gallery/desktop-retention-cohorts.png",
    "assets/gallery/desktop-revenue-trends.png",
    "assets/gallery/desktop-sales-overview.png",
    "assets/gallery/desktop-sales-predictive.png",
    "assets/gallery/desktop-source-health.png",
    "assets/gallery/desktop-workflow.png",
    "assets/gallery/interactive-steps/01-desktop-start.png",
    "assets/gallery/interactive-steps/02-sales-opened.png",
    "assets/gallery/interactive-steps/03-sales-adjusted.png",
    "assets/gallery/interactive-steps/04-spotlight.png",
    "assets/gallery/interactive-steps/05-compare.png",
    "assets/gallery/interactive-steps/06-filters.png",
    "assets/gallery/interactive-steps/07-source-health.png",
    "assets/gallery/interactive-steps/08-account-action-board.png",
    "assets/gallery/interactive-steps/09-workflow-finish.png",
    "assets/gallery/nextgen-demo.gif",
    "assets/gallery/nextgen-demo.webm",
)


def build_tour(root: Path, output: Path) -> None:
    root = root.resolve()
    planned = []
    for name in APPROVED_FILES:
        source = root / name
        if not source.is_file() or source.resolve() != source:
            raise ValueError(f"Missing or linked public asset: {name}")
        destination = name.removeprefix("public-demo/")
        planned.append((source, output / destination))
    # Even an approved manifest is unsafe if the upload directory has stale files.
    output.mkdir(parents=True, exist_ok=False)
    for source, destination in planned:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new, non-existing staging directory")
    build_tour(ROOT, parser.parse_args().output)
