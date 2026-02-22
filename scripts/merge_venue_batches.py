#!/usr/bin/env python3
"""Merge 12 regional venue batch CSVs into a single output file."""

import csv
import sys
from pathlib import Path

EXPECTED_COLUMNS = [
    "venue_id", "place_id", "name", "type", "address", "postcode",
    "latitude", "longitude", "website_url", "instagram_url",
    "has_website", "has_instagram", "opens_weekday", "nearest_green_space",
    "distance_to_green_km", "gentrified_score", "runner_score", "ops_score",
    "total_score", "data_confidence", "source_method", "notes"
]


def merge_batches(batch_dir: str = "output/batches",
                  output_file: str = "output/uk_runner_venues.csv") -> int:
    """Merge all batch CSVs into one. Returns total row count."""
    batch_path = Path(batch_dir)
    files = sorted(batch_path.glob("venues_*.csv"))

    if not files:
        print(f"No batch files found in {batch_dir}")
        sys.exit(1)

    all_rows = []
    skipped_files = []

    for filepath in files:
        with open(filepath, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)

            if reader.fieldnames is None:
                skipped_files.append(str(filepath))
                continue

            actual_cols = [c.strip() for c in reader.fieldnames]
            if set(EXPECTED_COLUMNS) - set(actual_cols):
                print(f"  [WARN] {filepath.name}: missing columns, skipping")
                skipped_files.append(str(filepath))
                continue

            batch_rows = list(reader)
            print(f"  {filepath.name}: {len(batch_rows)} venues")
            all_rows.extend(batch_rows)

    if skipped_files:
        print(f"\nSkipped {len(skipped_files)} file(s) with schema issues")

    # Sort by place_id (numeric), then total_score descending
    def sort_key(row):
        try:
            pid = int(row.get("place_id", "0"))
        except ValueError:
            pid = 0
        try:
            score = int(row.get("total_score", "0"))
        except ValueError:
            score = 0
        return (pid, -score)

    all_rows.sort(key=sort_key)

    # Reassign venue_ids
    for i, row in enumerate(all_rows, start=1):
        row["venue_id"] = f"v_{i:04d}"

    # Write output
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=EXPECTED_COLUMNS)
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"\nMerged {len(all_rows)} venues from {len(files)} batch(es)")
    print(f"Output: {output_file}")
    return len(all_rows)


def main():
    batch_dir = sys.argv[1] if len(sys.argv) > 1 else "output/batches"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "output/uk_runner_venues.csv"

    print("Merging venue batches")
    print("=" * 60)
    merge_batches(batch_dir, output_file)


if __name__ == "__main__":
    main()
