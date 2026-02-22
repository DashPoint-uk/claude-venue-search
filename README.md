# Claude Venue Search

Uses Claude Agent with WebSearch to build comprehensive CSV datasets of independent, gentrified, runner-friendly venues across UK cities and towns.

## Output

Two CSV datasets:

1. **`output/uk_places.csv`** - All UK cities + major towns (population >= 25,000). ~200-250 places.
2. **`output/uk_runner_venues.csv`** - Independent cafes, coffee shops, brunch spots, restaurants and bars scored for gentrification, runner-friendliness, and operational quality.

## How It Works

### Three-Phase Pipeline

**Phase 1: Places** - Claude searches for all UK cities (76 official) and towns >= 25k population using ONS/NRS/NISRA census data via web search.

**Phase 2: Venues** - 12 regional batches. For each place, Claude web-searches for independent venues, verifies them via website fetching, checks against a chain blacklist (~120 brands), and scores each venue on a 0-100 rubric.

**Phase 3: Merge** - Validates all batch CSVs, merges them, deduplicates on (name, postcode), and produces coverage stats.

### Scoring (0-100)

| Category | Max | Criteria |
|----------|-----|----------|
| Gentrified | 45 | Specialty coffee, aesthetic, menu quality, neighbourhood, online presence |
| Runner | 45 | Green space proximity, early opening, post-run friendly, parkrun proximity |
| Operational | 10 | Has website, has Instagram, rating >= 4.3, consistent hours |

Minimum threshold: **50 points** to be included.

### Chain Exclusion

All major UK chains are excluded (~120 brands): Costa, Starbucks, Nero, Pret, Greggs, Wetherspoons, Nando's, plus borderline chains like Dishoom, Honest Burgers, and Grind.

## Prerequisites

- [Claude Code CLI](https://docs.anthropic.com/en/docs/claude-code) installed and authenticated
- Python 3.10+
- Web search enabled in Claude Code

## Usage

```bash
# Run the full pipeline
./run.sh

# Run individual phases
./run.sh places             # Phase 1 only
./run.sh venues             # Phase 2: all regions
./run.sh venues north_east  # Phase 2: single region
./run.sh merge              # Phase 3 only
./run.sh stats              # Coverage report only
```

### Running a Single Region (testing)

```bash
./run.sh venues north_east
```

This processes just the North East (~5-10 places), useful for testing the pipeline before running all 12 regions.

## Project Structure

```
├── CLAUDE.md                      # Agent instructions
├── run.sh                         # Orchestrator script
├── config/
│   ├── chain_blacklist.json       # ~120 UK chain brands to exclude
│   ├── uk_regions.json            # 12 region batch definitions
│   └── scoring_rubric.md          # Detailed scoring criteria
├── prompts/
│   ├── 01_generate_places.md      # Phase 1: Build uk_places.csv
│   ├── 02_generate_venues.md      # Phase 2: Venues per region batch
│   └── 03_validate_and_merge.md   # Phase 3: Merge + deduplicate
├── scripts/
│   ├── validate_places.py         # Schema + content validation
│   ├── validate_venues.py         # Chain check + score bounds
│   ├── merge_venue_batches.py     # Combine 12 region CSVs
│   ├── deduplicate.py             # Dedup on name + postcode
│   └── stats.py                   # Coverage + quality summary
└── output/
    ├── uk_places.csv              # Final places list
    ├── uk_runner_venues.csv       # Final merged venues
    └── batches/                   # Per-region intermediate CSVs
```

## CSV Schemas

### uk_places.csv

| Column | Type | Description |
|--------|------|-------------|
| place_id | int | Sequential ID |
| name | string | Place name |
| nation | string | England/Wales/Scotland/Northern Ireland |
| region | string | One of 12 regions |
| population_estimate | int | Rounded to nearest 1000 |
| is_official_city | bool | Official UK city status |
| size_tier | string | major/mid/small |
| latitude | float | Decimal degrees |
| longitude | float | Decimal degrees |
| venue_target | int | 10/5/3 based on size |

### uk_runner_venues.csv

| Column | Type | Description |
|--------|------|-------------|
| venue_id | string | Unique ID (v_0001) |
| place_id | int | References uk_places.csv |
| name | string | Venue name |
| type | string | cafe/restaurant/bar/bakery/brunch_spot/coffee_shop |
| address | string | Full street address |
| postcode | string | UK postcode |
| latitude | float | Decimal degrees |
| longitude | float | Decimal degrees |
| website_url | string | Full URL or empty |
| instagram_url | string | Full Instagram URL or empty |
| has_website | bool | Has a website |
| has_instagram | bool | Has Instagram |
| opens_weekday | string | HH:MM format |
| nearest_green_space | string | Name of nearest park/trail |
| distance_to_green_km | float | Distance in km |
| gentrified_score | int | 0-45 |
| runner_score | int | 0-45 |
| ops_score | int | 0-10 |
| total_score | int | 0-100 (minimum 50 for inclusion) |
| data_confidence | string | high/medium/low |
| source_method | string | web_search/knowledge/mixed |
| notes | string | Scoring justification |

## Estimated Runtime

Full pipeline: 4-8 hours (web search intensive). Individual region: 20-40 minutes.
