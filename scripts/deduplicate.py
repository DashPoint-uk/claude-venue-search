#!/usr/bin/env python3
"""Deduplicate venues on (name, postcode). Keep highest confidence then highest score."""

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

CONFIDENCE_RANK = {"high": 3, "medium": 2, "low": 1}


def deduplicate(filepath: str) -> int:
    """Deduplicate venues CSV in place. Returns number of duplicates removed."""
    path = Path(filepath)

    if not path.exists():
        print(f"File not found: {filepath}")
        sys.exit(1)

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    original_count = len(rows)

    # Group by dedup key: (name_lower, postcode_normalised)
    seen: dict[tuple[str, str], list[dict]] = {}

    for row in rows:
        name = row.get("name", "").strip().lower()
        postcode = row.get("postcode", "").strip().upper().replace(" ", "")
        key = (name, postcode)

        if key not in seen:
            seen[key] = []
        seen[key].append(row)

    # For each group, keep the best row
    deduped = []
    duplicates_removed = 0

    for key, group in seen.items():
        if len(group) == 1:
            deduped.append(group[0])
        else:
            # Sort: highest confidence first, then highest total_score
            group.sort(key=lambda r: (
                CONFIDENCE_RANK.get(r.get("data_confidence", "low"), 0),
                int(r.get("total_score", "0"))
            ), reverse=True)
            deduped.append(group[0])
            duplicates_removed += len(group) - 1

    # Sort by place_id then total_score descending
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

    deduped.sort(key=sort_key)

    # Reassign venue_ids
    for i, row in enumerate(deduped, start=1):
        row["venue_id"] = f"v_{i:04d}"

    # Write back
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=EXPECTED_COLUMNS)
        writer.writeheader()
        writer.writerows(deduped)

    return duplicates_removed


def main():
    filepath = sys.argv[1] if len(sys.argv) > 1 else "output/uk_runner_venues.csv"

    print(f"Deduplicating: {filepath}")
    print("=" * 60)

    removed = deduplicate(filepath)

    with open(filepath, newline="", encoding="utf-8") as f:
        final_count = sum(1 for _ in csv.DictReader(f))

    print(f"Duplicates removed: {removed}")
    print(f"Final venue count: {final_count}")


if __name__ == "__main__":
    main()
