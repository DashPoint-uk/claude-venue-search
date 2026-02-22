#!/usr/bin/env python3
"""Coverage and quality summary for the venue dataset."""

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path


def load_places(filepath: str = "output/uk_places.csv") -> dict:
    """Load places CSV into a dict keyed by place_id."""
    path = Path(filepath)
    if not path.exists():
        return {}

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return {row["place_id"].strip(): row for row in reader}


def load_venues(filepath: str = "output/uk_runner_venues.csv") -> list[dict]:
    """Load venues CSV into a list of dicts."""
    path = Path(filepath)
    if not path.exists():
        return []

    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def print_stats(places_file: str = "output/uk_places.csv",
                venues_file: str = "output/uk_runner_venues.csv"):
    """Print comprehensive coverage and quality stats."""
    places = load_places(places_file)
    venues = load_venues(venues_file)

    if not places:
        print(f"No places data found at {places_file}")
        sys.exit(1)

    if not venues:
        print(f"No venues data found at {venues_file}")
        sys.exit(1)

    # Basic counts
    total_places = len(places)
    total_venues = len(venues)

    # Venues per place
    venues_per_place: dict[str, list[dict]] = defaultdict(list)
    for v in venues:
        pid = v.get("place_id", "").strip()
        venues_per_place[pid].append(v)

    places_with_venues = sum(1 for pid in places if pid in venues_per_place)
    places_without_venues = total_places - places_with_venues

    # Confidence breakdown
    confidence_counts = Counter(v.get("data_confidence", "unknown").strip() for v in venues)

    # Score stats
    scores = []
    for v in venues:
        try:
            scores.append(int(v.get("total_score", "0")))
        except ValueError:
            pass

    avg_score = sum(scores) / len(scores) if scores else 0

    # Score distribution
    exceptional = sum(1 for s in scores if 80 <= s <= 100)
    very_good = sum(1 for s in scores if 65 <= s < 80)
    good = sum(1 for s in scores if 50 <= s < 65)
    below = sum(1 for s in scores if s < 50)

    # By region
    region_stats: dict[str, dict] = defaultdict(lambda: {"venues": 0, "places": 0, "place_ids": set()})
    for pid, place in places.items():
        region = place.get("region", "Unknown").strip()
        region_stats[region]["place_ids"].add(pid)

    for v in venues:
        pid = v.get("place_id", "").strip()
        if pid in places:
            region = places[pid].get("region", "Unknown").strip()
            region_stats[region]["venues"] += 1

    for region in region_stats:
        region_stats[region]["places"] = len(region_stats[region]["place_ids"])

    # Venue types
    type_counts = Counter(v.get("type", "unknown").strip() for v in venues)

    # Places below target
    shortfalls = []
    for pid, place in places.items():
        name = place.get("name", "").strip()
        try:
            target = int(place.get("venue_target", "0"))
        except ValueError:
            target = 0
        actual = len(venues_per_place.get(pid, []))
        if actual < target:
            shortfalls.append((name, target, actual, target - actual))

    shortfalls.sort(key=lambda x: x[3], reverse=True)

    # Source method breakdown
    source_counts = Counter(v.get("source_method", "unknown").strip() for v in venues)

    # Print report
    print("=" * 60)
    print("  UK Runner Venues - Coverage Report")
    print("=" * 60)

    print(f"\nTotal places in uk_places.csv: {total_places}")
    print(f"Places with at least 1 venue:  {places_with_venues} ({places_with_venues*100//total_places}%)")
    print(f"Places with 0 venues:          {places_without_venues}")

    print(f"\nTotal venues: {total_venues}")
    for level in ["high", "medium", "low"]:
        count = confidence_counts.get(level, 0)
        pct = count * 100 // total_venues if total_venues else 0
        print(f"  {level}: {count} ({pct}%)")

    avg_per_place = total_venues / places_with_venues if places_with_venues else 0
    print(f"\nAverage venues per place (with venues): {avg_per_place:.1f}")
    print(f"Average total_score: {avg_score:.1f}")

    print(f"\nBy region:")
    region_order = [
        "London", "South East", "South West", "East of England",
        "East Midlands", "West Midlands", "Yorkshire and the Humber",
        "North West", "North East", "Wales", "Scotland", "Northern Ireland"
    ]
    for region in region_order:
        stats = region_stats.get(region, {"venues": 0, "places": 0})
        print(f"  {region}: {stats['venues']} venues across {stats['places']} places")

    print(f"\nScore distribution:")
    print(f"  80-100 (Exceptional): {exceptional}")
    print(f"  65-79  (Very Good):   {very_good}")
    print(f"  50-64  (Good):        {good}")
    if below:
        print(f"  <50    (Below bar):   {below} [WARNING]")

    print(f"\nVenue types:")
    for vtype, count in type_counts.most_common():
        print(f"  {vtype}: {count}")

    print(f"\nSource methods:")
    for source, count in source_counts.most_common():
        pct = count * 100 // total_venues if total_venues else 0
        print(f"  {source}: {count} ({pct}%)")

    if shortfalls:
        print(f"\nPlaces below target ({len(shortfalls)}):")
        for name, target, actual, deficit in shortfalls[:20]:
            print(f"  {name}: target={target}, actual={actual} (shortfall: {deficit})")
        if len(shortfalls) > 20:
            print(f"  ... and {len(shortfalls) - 20} more")
    else:
        print(f"\nAll places met their venue targets!")

    print("\n" + "=" * 60)


def main():
    places_file = sys.argv[1] if len(sys.argv) > 1 else "output/uk_places.csv"
    venues_file = sys.argv[2] if len(sys.argv) > 2 else "output/uk_runner_venues.csv"
    print_stats(places_file, venues_file)


if __name__ == "__main__":
    main()
