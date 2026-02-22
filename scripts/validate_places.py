#!/usr/bin/env python3
"""Validate uk_places.csv schema and content."""

import csv
import sys
from pathlib import Path

EXPECTED_COLUMNS = [
    "place_id", "name", "nation", "region", "population_estimate",
    "is_official_city", "size_tier", "latitude", "longitude", "venue_target"
]

VALID_NATIONS = {"England", "Wales", "Scotland", "Northern Ireland"}

VALID_REGIONS = {
    "London", "South East", "South West", "East of England",
    "East Midlands", "West Midlands", "Yorkshire and the Humber",
    "North West", "North East", "Wales", "Scotland", "Northern Ireland"
}

VALID_SIZE_TIERS = {"major", "mid", "small"}

# Well-known UK cities that must be present
REQUIRED_CITIES = {
    "London", "Edinburgh", "Cardiff", "Belfast", "Birmingham",
    "Manchester", "Liverpool", "Leeds", "Glasgow", "Bristol",
    "Newcastle upon Tyne", "Sheffield", "Nottingham", "Southampton",
    "Oxford", "Cambridge", "York", "Aberdeen", "Dundee", "Swansea"
}


def validate_places(filepath: str) -> tuple[list[str], list[str]]:
    """Validate places CSV. Returns (errors, warnings)."""
    errors = []
    warnings = []
    path = Path(filepath)

    if not path.exists():
        return [f"File not found: {filepath}"], []

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        # Check columns
        if reader.fieldnames != EXPECTED_COLUMNS:
            missing = set(EXPECTED_COLUMNS) - set(reader.fieldnames or [])
            extra = set(reader.fieldnames or []) - set(EXPECTED_COLUMNS)
            if missing:
                errors.append(f"Missing columns: {missing}")
            if extra:
                warnings.append(f"Extra columns: {extra}")

        rows = list(reader)

    if not rows:
        return ["CSV is empty"], []

    seen_ids = set()
    seen_names = {}
    found_cities = set()

    for i, row in enumerate(rows, start=2):  # Line 2 = first data row
        place_id = row.get("place_id", "").strip()
        name = row.get("name", "").strip()
        nation = row.get("nation", "").strip()
        region = row.get("region", "").strip()
        pop_str = row.get("population_estimate", "").strip()
        is_city = row.get("is_official_city", "").strip().lower()
        size_tier = row.get("size_tier", "").strip()
        lat_str = row.get("latitude", "").strip()
        lon_str = row.get("longitude", "").strip()
        target_str = row.get("venue_target", "").strip()

        # place_id
        if not place_id:
            errors.append(f"Row {i}: missing place_id")
        elif place_id in seen_ids:
            errors.append(f"Row {i}: duplicate place_id '{place_id}'")
        seen_ids.add(place_id)

        # name
        if not name:
            errors.append(f"Row {i}: missing name")
        else:
            key = (name.lower(), region.lower())
            if key in seen_names:
                errors.append(f"Row {i}: duplicate name '{name}' in region '{region}' (first seen row {seen_names[key]})")
            seen_names[key] = i
            if name in REQUIRED_CITIES:
                found_cities.add(name)

        # nation
        if nation not in VALID_NATIONS:
            errors.append(f"Row {i} ({name}): invalid nation '{nation}'")

        # region
        if region not in VALID_REGIONS:
            errors.append(f"Row {i} ({name}): invalid region '{region}'")

        # population
        try:
            pop = int(pop_str)
            if pop < 1000 and is_city != "true":
                warnings.append(f"Row {i} ({name}): very low population {pop}")
        except ValueError:
            errors.append(f"Row {i} ({name}): invalid population '{pop_str}'")

        # is_official_city
        if is_city not in ("true", "false"):
            errors.append(f"Row {i} ({name}): is_official_city must be true/false, got '{is_city}'")

        # size_tier
        if size_tier not in VALID_SIZE_TIERS:
            errors.append(f"Row {i} ({name}): invalid size_tier '{size_tier}'")

        # latitude
        try:
            lat = float(lat_str)
            if not (49.0 <= lat <= 61.0):
                warnings.append(f"Row {i} ({name}): latitude {lat} outside UK range (49-61)")
        except ValueError:
            errors.append(f"Row {i} ({name}): invalid latitude '{lat_str}'")

        # longitude
        try:
            lon = float(lon_str)
            if not (-8.5 <= lon <= 2.0):
                warnings.append(f"Row {i} ({name}): longitude {lon} outside UK range (-8.5 to 2.0)")
        except ValueError:
            errors.append(f"Row {i} ({name}): invalid longitude '{lon_str}'")

        # venue_target
        try:
            target = int(target_str)
            expected = {"major": 10, "mid": 5, "small": 3}.get(size_tier)
            if expected and target != expected:
                warnings.append(f"Row {i} ({name}): venue_target {target} doesn't match size_tier '{size_tier}' (expected {expected})")
        except ValueError:
            errors.append(f"Row {i} ({name}): invalid venue_target '{target_str}'")

    # Check required cities
    missing_cities = REQUIRED_CITIES - found_cities
    if missing_cities:
        warnings.append(f"Missing expected cities: {missing_cities}")

    # Summary checks
    total = len(rows)
    if total < 150:
        warnings.append(f"Only {total} places found (expected ~200-250)")
    elif total > 350:
        warnings.append(f"{total} places found (expected ~200-250, may have duplicates)")

    cities = sum(1 for r in rows if r.get("is_official_city", "").strip().lower() == "true")
    if cities < 70:
        warnings.append(f"Only {cities} official cities (expected ~76)")

    return errors, warnings


def main():
    if len(sys.argv) < 2:
        filepath = "output/uk_places.csv"
    else:
        filepath = sys.argv[1]

    print(f"Validating: {filepath}")
    print("=" * 60)

    errors, warnings = validate_places(filepath)

    if warnings:
        print(f"\nWarnings ({len(warnings)}):")
        for w in warnings:
            print(f"  [WARN] {w}")

    if errors:
        print(f"\nErrors ({len(errors)}):")
        for e in errors:
            print(f"  [ERROR] {e}")
        print(f"\nValidation FAILED with {len(errors)} error(s)")
        sys.exit(1)
    else:
        print(f"\nValidation PASSED ({len(warnings)} warning(s))")
        sys.exit(0)


if __name__ == "__main__":
    main()
