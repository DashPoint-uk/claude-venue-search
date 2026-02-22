# Phase 3: Validate and Merge Venue Batches

## Objective

Validate all 12 regional venue batch CSVs, merge them into a single `output/uk_runner_venues.csv`, deduplicate, and produce a coverage report.

## Instructions

### Step 1: Validate Each Batch

For each file in `output/batches/venues_*.csv`:

1. **Schema check**: Verify the CSV has exactly 22 columns matching the expected schema:
   ```
   venue_id, place_id, name, type, address, postcode, latitude, longitude,
   website_url, instagram_url, has_website, has_instagram,
   opens_weekday, nearest_green_space, distance_to_green_km,
   gentrified_score, runner_score, ops_score, total_score,
   data_confidence, source_method, notes
   ```

2. **Score bounds check**:
   - gentrified_score: 0-45
   - runner_score: 0-45
   - ops_score: 0-10
   - total_score: 0-100
   - total_score should equal gentrified_score + runner_score + ops_score
   - All venues should have total_score >= 50

3. **Chain check**: Re-verify no venue names match `config/chain_blacklist.json`

4. **Postcode validation**: Check UK postcode format (letter-number patterns)

5. **Type validation**: Ensure `type` is one of: cafe, restaurant, bar, bakery, brunch_spot, coffee_shop

6. **Confidence validation**: Ensure `data_confidence` is one of: high, medium, low

7. **place_id validation**: Ensure every `place_id` references a valid ID in `output/uk_places.csv`

Report any validation errors but continue processing (don't fail on warnings).

### Step 2: Merge All Batches

1. Read all valid batch CSVs from `output/batches/`
2. Concatenate all rows (preserving headers from first file only)
3. Sort by place_id (ascending), then total_score (descending) within each place

### Step 3: Deduplicate

Remove duplicate venues based on:
- Primary key: (name, postcode) - exact match after lowercasing and trimming
- Secondary check: If name matches but postcode differs, keep both (may be different branches)
- If duplicates found, keep the one with higher data_confidence, then higher total_score

### Step 4: Reassign venue_ids

After merge and dedup, reassign venue_ids sequentially:
- Format: "v_{sequential_number}" padded to 4 digits (e.g., "v_0001")

### Step 5: Write Final Output

Write the merged, deduplicated, re-indexed CSV to `output/uk_runner_venues.csv`

### Step 6: Generate Coverage Report

Print a summary including:

```
=== UK Runner Venues - Coverage Report ===

Total places in uk_places.csv: {N}
Places with at least 1 venue: {N} ({pct}%)
Places with 0 venues: {N}

Total venues: {N}
  - High confidence: {N} ({pct}%)
  - Medium confidence: {N} ({pct}%)
  - Low confidence: {N} ({pct}%)

Average venues per place: {avg}
Average total_score: {avg}

By region:
  London: {N} venues across {N} places
  South East: {N} venues across {N} places
  ...

Score distribution:
  80-100 (Exceptional): {N}
  65-79 (Very Good): {N}
  50-64 (Good): {N}

Venue types:
  cafe: {N}
  coffee_shop: {N}
  brunch_spot: {N}
  restaurant: {N}
  bar: {N}
  bakery: {N}

Places below target:
  {place_name}: target={T}, actual={A} (shortfall: {S})
  ...

Validation warnings: {N}
```

## Validation Script Alternative

If preferred, you can run the Python validation scripts instead:
```bash
python3 scripts/validate_places.py output/uk_places.csv
python3 scripts/validate_venues.py output/batches/
python3 scripts/merge_venue_batches.py
python3 scripts/deduplicate.py output/uk_runner_venues.csv
python3 scripts/stats.py
```

The manual process above and the Python scripts should produce equivalent results.
