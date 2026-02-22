# Claude Venue Search - Agent Instructions

## Project Purpose

This project uses Claude Agent with WebSearch to generate two comprehensive CSV datasets:
1. **uk_places.csv** - All UK cities + major towns (population >= 25,000)
2. **uk_runner_venues.csv** - Independent, gentrified, runner-friendly cafes/bars/restaurants per place

## Execution Model

The pipeline runs in three phases, each driven by a prompt in `prompts/`. The orchestrator (`run.sh`) invokes Claude Code for each phase.

### Phase 1: Places
- Single invocation using `prompts/01_generate_places.md`
- Uses WebSearch to find all UK cities and towns >= 25k population
- Outputs `output/uk_places.csv`
- Validated by `scripts/validate_places.py`

### Phase 2: Venues (12 batches)
- One invocation per region using `prompts/02_generate_venues.md`
- Each batch reads `output/uk_places.csv` to get places for that region
- Uses WebSearch + WebFetch to find and verify real venues
- Checks each candidate against `config/chain_blacklist.json`
- Scores using `config/scoring_rubric.md`
- Outputs to `output/batches/venues_{region_id}.csv`

### Phase 3: Validate & Merge
- Single invocation using `prompts/03_validate_and_merge.md`
- Merges all batch CSVs into `output/uk_runner_venues.csv`
- Deduplicates, validates, and prints stats

## Key Rules

### Web Search is Mandatory
- Every venue MUST be verified via WebSearch before inclusion
- Never hallucinate or invent venue details
- If web search fails for a place, note it and move on - never pad with fake data
- Set `data_confidence` honestly: high/medium/low based on verification level

### Chain Exclusion
- Load `config/chain_blacklist.json` and check every candidate venue
- Reject any venue whose name contains a blacklisted string (case-insensitive)
- For names in `exact_match_only`, use exact matching to avoid false positives

### Quality Over Quantity
- Minimum score threshold: total_score >= 50
- If a town only has 2 good venues instead of target 3, output 2
- Never include a venue you're not confident actually exists
- The `data_confidence` field must reflect actual verification level

### CSV Schemas

**uk_places.csv:**
```
place_id,name,nation,region,population_estimate,is_official_city,size_tier,latitude,longitude,venue_target
```

**uk_runner_venues.csv (and batch files):**
```
venue_id,place_id,name,type,address,postcode,latitude,longitude,website_url,instagram_url,has_website,has_instagram,opens_weekday,nearest_green_space,distance_to_green_km,gentrified_score,runner_score,ops_score,total_score,data_confidence,source_method,notes
```

### Venue Types
Valid values for `type`: cafe, restaurant, bar, bakery, brunch_spot, coffee_shop

### Scoring
Follow `config/scoring_rubric.md` exactly. Three categories:
- Gentrified (0-45): specialty coffee, aesthetic, menu, neighbourhood, online presence
- Runner (0-45): green space proximity, early opening, post-run friendly, parkrun proximity
- Ops (0-10): website, Instagram, rating, hours

## File Locations

| File | Purpose |
|------|---------|
| `config/chain_blacklist.json` | ~120 chain brands to exclude |
| `config/uk_regions.json` | 12 region batch definitions |
| `config/scoring_rubric.md` | Detailed scoring criteria |
| `prompts/01_generate_places.md` | Phase 1 prompt |
| `prompts/02_generate_venues.md` | Phase 2 prompt template |
| `prompts/03_validate_and_merge.md` | Phase 3 prompt |
| `scripts/validate_places.py` | Places CSV validation |
| `scripts/validate_venues.py` | Venues CSV validation |
| `scripts/merge_venue_batches.py` | Merge 12 batch CSVs |
| `scripts/deduplicate.py` | Deduplicate on name+postcode |
| `scripts/stats.py` | Coverage and quality summary |

## Search Strategies

When searching for venues in a place, use these search patterns:
1. `"{place} best independent coffee shops cafes 2025 2026"`
2. `"{place} best independent brunch restaurants gentrified"`
3. `"{place} specialty coffee near {main_park_or_green_space}"`
4. `"{place} best cafes for runners cyclists"`

For each candidate:
1. WebFetch the venue's website to confirm address, hours, independence
2. Search for `"{venue_name} {place} Instagram"` to find Instagram URL
3. Check against chain blacklist
4. Score using the rubric
5. Only include if total_score >= 50
