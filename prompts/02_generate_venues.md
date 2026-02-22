# Phase 2: Generate Venues for Region: {REGION_NAME}

## Objective

Find and score independent, gentrified, runner-friendly cafes/bars/restaurants for all places in the **{REGION_NAME}** region.

## Setup

1. Read `output/uk_places.csv` and filter to rows where `region` = "{REGION_NAME}"
2. Read `config/chain_blacklist.json` to load the exclusion list
3. Read `config/scoring_rubric.md` to understand scoring criteria

## Per-Place Procedure

For each place in this region, find venues up to the `venue_target` count:

### Step 1: Search for Candidates

Run these web searches:
1. `"{place_name} best independent coffee shops cafes 2025 2026"`
2. `"{place_name} best independent brunch restaurants gentrified"`
3. `"{place_name} specialty coffee near {likely_park_name}"`
4. `"{place_name} best cafes for runners cyclists"`
5. `"{place_name} best brunch spots independent"`

For London specifically, search by neighbourhood:
- Hackney, Shoreditch, Peckham, Brixton, Dalston, Bermondsey
- Islington, Clerkenwell, Notting Hill, Fulham, Battersea
- Clapham, Balham, Crouch End, Stoke Newington

### Step 2: Verify Each Candidate

For each promising venue found in search results:

1. **Chain check**: Compare venue name against `config/chain_blacklist.json`
   - Case-insensitive contains match for most entries
   - Exact match for names in the `exact_match_only` list
   - If it's a chain, skip immediately

2. **Web verification**: Use WebFetch on the venue's website (if found) to confirm:
   - Actual address and postcode
   - Opening hours (especially weekday morning opening time)
   - Menu/offering (specialty coffee? brunch? quality food?)
   - Whether it's genuinely independent (not a chain with a different name)

3. **Instagram search**: Search `"{venue_name} {place_name} Instagram"` to find their Instagram URL

4. **Green space proximity**: Search `"{venue_address} nearest park green space"` or use your knowledge to estimate distance to nearest green space / running route

### Step 3: Score Each Venue

Apply the scoring rubric from `config/scoring_rubric.md`:

**Gentrified (0-45):**
- Specialty coffee quality (0-10)
- Aesthetic & design (0-10)
- Menu quality (0-10)
- Neighbourhood (0-10)
- Online presence (0-5)

**Runner (0-45):**
- Distance to green space (0-15): <=0.5km=15, <=1km=10, <=1.5km=5
- Early opening (0-15): 07:00=15, 07:30=10, 08:00=5
- Post-run friendly (0-10)
- Parkrun proximity (0-5)

**Ops (0-10):**
- Has website (+3)
- Has Instagram (+3)
- Rating >= 4.3 (+2)
- Consistent hours (+2)

### Step 4: Select and Filter

- Calculate total_score = gentrified_score + runner_score + ops_score
- **Discard any venue with total_score < 50**
- Select the top venues per place (up to venue_target)
- If fewer venues meet the threshold than the target, that's OK - quality over quantity

### Step 5: Set Data Confidence

For each venue, set `data_confidence`:
- **high**: Name, address, hours, and 2+ scoring criteria confirmed via web
- **medium**: Venue exists (web-confirmed) but some details from training knowledge
- **low**: Primarily from training knowledge (web search insufficient)

Set `source_method`:
- **web_search**: All key data from web search results
- **knowledge**: Primarily from training data
- **mixed**: Combination of both

## Output

Write results to `output/batches/venues_{REGION_ID}.csv` with this exact schema:

```csv
venue_id,place_id,name,type,address,postcode,latitude,longitude,website_url,instagram_url,has_website,has_instagram,opens_weekday,nearest_green_space,distance_to_green_km,gentrified_score,runner_score,ops_score,total_score,data_confidence,source_method,notes
```

Field definitions:
- `venue_id`: Format "{REGION_ID}_{sequential_number}" (e.g., "london_001")
- `place_id`: Must match a place_id from uk_places.csv
- `name`: Venue name (no quotes unless name contains commas)
- `type`: One of: cafe, restaurant, bar, bakery, brunch_spot, coffee_shop
- `address`: Full street address
- `postcode`: UK postcode (e.g., "E8 1HJ")
- `latitude`, `longitude`: Decimal degrees (approximate is OK)
- `website_url`: Full URL or empty
- `instagram_url`: Full Instagram URL or empty
- `has_website`: true/false
- `has_instagram`: true/false
- `opens_weekday`: Time in HH:MM format (e.g., "07:00")
- `nearest_green_space`: Name of nearest park/green space
- `distance_to_green_km`: Decimal (e.g., 0.3)
- `gentrified_score`: Integer 0-45
- `runner_score`: Integer 0-45
- `ops_score`: Integer 0-10
- `total_score`: Integer 0-100
- `data_confidence`: high, medium, or low
- `source_method`: web_search, knowledge, or mixed
- `notes`: Brief justification for scoring, any caveats

## Important Rules

1. **Never invent venues.** Every venue must come from web search results or be a venue you are highly confident exists from training data.
2. **Never include chains.** Always check against the blacklist.
3. **Quality over quantity.** Output fewer venues rather than padding with unverified entries.
4. **Be honest about confidence.** If you couldn't verify something, say so.
5. **CSV must be valid.** Quote any fields containing commas. Ensure consistent column count on every row.
6. **Postcodes must look valid.** UK postcodes follow patterns like "SW1A 1AA", "M1 1AA", "EH1 1BB".
