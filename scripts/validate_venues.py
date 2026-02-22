#!/usr/bin/env python3
"""Validate venue batch CSVs: schema, chain check, score bounds, postcodes."""

import csv
import json
import re
import sys
from pathlib import Path

EXPECTED_COLUMNS = [
    "venue_id", "place_id", "name", "type", "address", "postcode",
    "latitude", "longitude", "website_url", "instagram_url",
    "has_website", "has_instagram", "opens_weekday", "nearest_green_space",
    "distance_to_green_km", "gentrified_score", "runner_score", "ops_score",
    "total_score", "data_confidence", "source_method", "notes"
]

VALID_TYPES = {"cafe", "restaurant", "bar", "bakery", "brunch_spot", "coffee_shop"}
VALID_CONFIDENCE = {"high", "medium", "low"}
VALID_SOURCE = {"web_search", "knowledge", "mixed"}

# UK postcode regex (loose match)
UK_POSTCODE_RE = re.compile(
    r"^[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}$", re.IGNORECASE
)

TIME_RE = re.compile(r"^\d{2}:\d{2}$")


def load_chain_blacklist(config_dir: str = "config") -> tuple[list[str], list[str]]:
    """Load chain blacklist. Returns (contains_list, exact_list)."""
    path = Path(config_dir) / "chain_blacklist.json"
    if not path.exists():
        print(f"  [WARN] Chain blacklist not found at {path}")
        return [], []

    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    contains_list = []
    for key in ["coffee_chains", "fast_food", "casual_dining", "bakery_chains",
                 "pub_chains", "borderline_chains_exclude", "other_chains"]:
        contains_list.extend(data.get(key, []))

    exact_list = data.get("exact_match_only", [])
    return contains_list, exact_list


def is_chain(name: str, contains_list: list[str], exact_list: list[str]) -> str | None:
    """Check if venue name matches a chain. Returns matched chain name or None."""
    name_lower = name.lower().strip()

    for exact in exact_list:
        if name_lower == exact.lower().strip():
            return exact

    for chain in contains_list:
        chain_lower = chain.lower().strip()
        # Skip exact-match-only entries in contains check
        if chain in exact_list:
            continue
        if chain_lower in name_lower:
            return chain

    return None


def load_valid_place_ids(places_csv: str = "output/uk_places.csv") -> set[str]:
    """Load valid place IDs from places CSV."""
    path = Path(places_csv)
    if not path.exists():
        return set()

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return {row["place_id"].strip() for row in reader}


def validate_venues_file(filepath: str, contains_list: list[str],
                         exact_list: list[str], valid_place_ids: set[str]) -> tuple[list[str], list[str], int]:
    """Validate a single venues CSV. Returns (errors, warnings, row_count)."""
    errors = []
    warnings = []
    path = Path(filepath)

    if not path.exists():
        return [f"File not found: {filepath}"], [], 0

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        if reader.fieldnames is None:
            return [f"Cannot read headers from {filepath}"], [], 0

        actual_cols = [c.strip() for c in reader.fieldnames]
        if actual_cols != EXPECTED_COLUMNS:
            missing = set(EXPECTED_COLUMNS) - set(actual_cols)
            extra = set(actual_cols) - set(EXPECTED_COLUMNS)
            if missing:
                errors.append(f"Missing columns: {missing}")
            if extra:
                warnings.append(f"Extra columns: {extra}")

        rows = list(reader)

    seen_ids = set()

    for i, row in enumerate(rows, start=2):
        venue_id = row.get("venue_id", "").strip()
        place_id = row.get("place_id", "").strip()
        name = row.get("name", "").strip()
        vtype = row.get("type", "").strip()
        postcode = row.get("postcode", "").strip()
        lat_str = row.get("latitude", "").strip()
        lon_str = row.get("longitude", "").strip()
        opens = row.get("opens_weekday", "").strip()
        dist_str = row.get("distance_to_green_km", "").strip()
        gen_str = row.get("gentrified_score", "").strip()
        run_str = row.get("runner_score", "").strip()
        ops_str = row.get("ops_score", "").strip()
        total_str = row.get("total_score", "").strip()
        confidence = row.get("data_confidence", "").strip()
        source = row.get("source_method", "").strip()
        has_web = row.get("has_website", "").strip().lower()
        has_ig = row.get("has_instagram", "").strip().lower()

        # venue_id uniqueness
        if venue_id in seen_ids:
            errors.append(f"Row {i}: duplicate venue_id '{venue_id}'")
        seen_ids.add(venue_id)

        # name required
        if not name:
            errors.append(f"Row {i}: missing name")

        # chain check
        chain_match = is_chain(name, contains_list, exact_list)
        if chain_match:
            errors.append(f"Row {i} ({name}): matches chain '{chain_match}'")

        # type
        if vtype not in VALID_TYPES:
            errors.append(f"Row {i} ({name}): invalid type '{vtype}'")

        # postcode
        if postcode and not UK_POSTCODE_RE.match(postcode):
            warnings.append(f"Row {i} ({name}): postcode '{postcode}' doesn't match UK format")

        # place_id
        if valid_place_ids and place_id not in valid_place_ids:
            warnings.append(f"Row {i} ({name}): place_id '{place_id}' not found in uk_places.csv")

        # latitude
        try:
            lat = float(lat_str)
            if not (49.0 <= lat <= 61.0):
                warnings.append(f"Row {i} ({name}): latitude {lat} outside UK range")
        except ValueError:
            if lat_str:
                errors.append(f"Row {i} ({name}): invalid latitude '{lat_str}'")

        # longitude
        try:
            lon = float(lon_str)
            if not (-8.5 <= lon <= 2.0):
                warnings.append(f"Row {i} ({name}): longitude {lon} outside UK range")
        except ValueError:
            if lon_str:
                errors.append(f"Row {i} ({name}): invalid longitude '{lon_str}'")

        # opens_weekday
        if opens and not TIME_RE.match(opens):
            warnings.append(f"Row {i} ({name}): opens_weekday '{opens}' not in HH:MM format")

        # distance_to_green_km
        try:
            dist = float(dist_str)
            if dist < 0 or dist > 20:
                warnings.append(f"Row {i} ({name}): distance_to_green_km {dist} seems unreasonable")
        except ValueError:
            if dist_str:
                warnings.append(f"Row {i} ({name}): invalid distance_to_green_km '{dist_str}'")

        # scores
        try:
            gen = int(gen_str)
            if not (0 <= gen <= 45):
                errors.append(f"Row {i} ({name}): gentrified_score {gen} out of range 0-45")
        except ValueError:
            errors.append(f"Row {i} ({name}): invalid gentrified_score '{gen_str}'")
            gen = None

        try:
            run = int(run_str)
            if not (0 <= run <= 45):
                errors.append(f"Row {i} ({name}): runner_score {run} out of range 0-45")
        except ValueError:
            errors.append(f"Row {i} ({name}): invalid runner_score '{run_str}'")
            run = None

        try:
            ops = int(ops_str)
            if not (0 <= ops <= 10):
                errors.append(f"Row {i} ({name}): ops_score {ops} out of range 0-10")
        except ValueError:
            errors.append(f"Row {i} ({name}): invalid ops_score '{ops_str}'")
            ops = None

        try:
            total = int(total_str)
            if not (0 <= total <= 100):
                errors.append(f"Row {i} ({name}): total_score {total} out of range 0-100")
            if total < 50:
                warnings.append(f"Row {i} ({name}): total_score {total} below threshold 50")
            if gen is not None and run is not None and ops is not None:
                expected_total = gen + run + ops
                if total != expected_total:
                    errors.append(f"Row {i} ({name}): total_score {total} != {gen}+{run}+{ops}={expected_total}")
        except ValueError:
            errors.append(f"Row {i} ({name}): invalid total_score '{total_str}'")

        # confidence
        if confidence not in VALID_CONFIDENCE:
            errors.append(f"Row {i} ({name}): invalid data_confidence '{confidence}'")

        # source
        if source not in VALID_SOURCE:
            errors.append(f"Row {i} ({name}): invalid source_method '{source}'")

        # has_website / has_instagram
        if has_web not in ("true", "false"):
            warnings.append(f"Row {i} ({name}): has_website should be true/false, got '{has_web}'")
        if has_ig not in ("true", "false"):
            warnings.append(f"Row {i} ({name}): has_instagram should be true/false, got '{has_ig}'")

    return errors, warnings, len(rows)


def main():
    if len(sys.argv) < 2:
        batch_dir = "output/batches"
    else:
        batch_dir = sys.argv[1]

    batch_path = Path(batch_dir)

    # Handle both directory and single file
    if batch_path.is_file():
        files = [batch_path]
    elif batch_path.is_dir():
        files = sorted(batch_path.glob("venues_*.csv"))
    else:
        print(f"Path not found: {batch_dir}")
        sys.exit(1)

    if not files:
        print(f"No venue CSV files found in {batch_dir}")
        sys.exit(1)

    contains_list, exact_list = load_chain_blacklist()
    valid_place_ids = load_valid_place_ids()

    total_errors = 0
    total_warnings = 0
    total_venues = 0

    print(f"Validating {len(files)} venue file(s)")
    print("=" * 60)

    for filepath in files:
        print(f"\n--- {filepath.name} ---")
        errors, warnings, count = validate_venues_file(
            str(filepath), contains_list, exact_list, valid_place_ids
        )
        total_venues += count

        if warnings:
            for w in warnings:
                print(f"  [WARN] {w}")
            total_warnings += len(warnings)

        if errors:
            for e in errors:
                print(f"  [ERROR] {e}")
            total_errors += len(errors)

        status = "FAIL" if errors else "OK"
        print(f"  {count} venues, {len(errors)} errors, {len(warnings)} warnings [{status}]")

    print("\n" + "=" * 60)
    print(f"Total: {total_venues} venues across {len(files)} file(s)")
    print(f"Errors: {total_errors}, Warnings: {total_warnings}")

    if total_errors > 0:
        print("Validation FAILED")
        sys.exit(1)
    else:
        print("Validation PASSED")
        sys.exit(0)


if __name__ == "__main__":
    main()
