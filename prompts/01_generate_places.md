# Phase 1: Generate uk_places.csv

## Objective

Create a comprehensive CSV of all UK cities and major towns (population >= 25,000) by searching authoritative sources.

## Instructions

### Step 1: Gather UK Cities

Use WebSearch to find the complete list of UK cities:
- Search: `"list of cities in the United Kingdom wikipedia"`
- Search: `"UK cities official list gov.uk 2024 2025"`
- There are 76 official cities in the UK (as of 2024). Capture all of them regardless of population.

### Step 2: Gather Towns >= 25,000 Population

Use WebSearch to find ONS/NRS/NISRA population data:
- Search: `"ONS built-up areas population England Wales 2021 census"`
- Search: `"largest towns in England by population 2021 census"`
- Search: `"NRS Scotland settlements population 2022"`
- Search: `"NISRA Northern Ireland towns population"`
- Search: `"UK towns population over 25000"`

Include every built-up area / settlement with estimated population >= 25,000.

### Step 3: Assign Regions

Map each place to one of these 12 regions:
- **England:** London, South East, South West, East of England, East Midlands, West Midlands, Yorkshire and the Humber, North West, North East
- **Wales:** Wales
- **Scotland:** Scotland
- **Northern Ireland:** Northern Ireland

Use your knowledge of UK geography, supplemented by web search if uncertain.

### Step 4: Determine Coordinates

For each place, provide approximate latitude and longitude (to 4 decimal places).
- Use well-known city centre coordinates
- These don't need to be exact - within ~1km of town centre is fine

### Step 5: Build the CSV

Output to `output/uk_places.csv` with this exact schema:

```csv
place_id,name,nation,region,population_estimate,is_official_city,size_tier,latitude,longitude,venue_target
```

Field definitions:
- `place_id`: Sequential integer starting at 1
- `name`: Place name (e.g., "London", "Brighton and Hove", "Edinburgh")
- `nation`: England, Wales, Scotland, or Northern Ireland
- `region`: One of the 12 regions listed above
- `population_estimate`: Rounded to nearest 1000
- `is_official_city`: true/false (true for 76 official cities)
- `size_tier`: major (pop >= 200,000), mid (pop >= 50,000), small (pop >= 25,000 OR is_official_city=true)
- `latitude`: Decimal degrees (e.g., 51.5074)
- `longitude`: Decimal degrees (e.g., -0.1278)
- `venue_target`: major=10, mid=5, small=3

### Expected Output

- Approximately 200-250 places
- All 76 official UK cities included
- All towns >= 25,000 population included
- No duplicates
- Sorted by region, then by population descending within each region

### Validation

After creating the CSV, verify:
1. All 76 official UK cities are present
2. London is included (region: London)
3. Edinburgh, Cardiff, Belfast are included
4. No duplicate place names within the same region
5. All populations are >= 25,000 (except small official cities)
6. All venue_targets match the size_tier rules
7. CSV is valid (no unescaped commas in fields, consistent column count)

### Quality Notes

- For places with complex names (e.g., "Brighton and Hove", "Stoke-on-Trent"), use the commonly accepted name
- If population data conflicts between sources, use the most recent census data (2021 for England/Wales, 2022 for Scotland)
- Some official cities are very small (e.g., St Davids, Wells, St Asaph) - include them with is_official_city=true even if population < 25,000
