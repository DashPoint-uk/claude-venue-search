#!/usr/bin/env bash
set -euo pipefail

# Claude Venue Search - Orchestrator
# Runs the three-phase pipeline using Claude Code CLI

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Colours for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() { echo -e "${BLUE}[$(date '+%H:%M:%S')]${NC} $*"; }
success() { echo -e "${GREEN}[$(date '+%H:%M:%S')] ✓${NC} $*"; }
warn() { echo -e "${YELLOW}[$(date '+%H:%M:%S')] ⚠${NC} $*"; }
error() { echo -e "${RED}[$(date '+%H:%M:%S')] ✗${NC} $*"; }

# Ensure output directories exist
mkdir -p output/batches

# Region IDs (must match config/uk_regions.json)
REGIONS=(
    "london"
    "south_east"
    "south_west"
    "east_of_england"
    "east_midlands"
    "west_midlands"
    "yorkshire_and_humber"
    "north_west"
    "north_east"
    "wales"
    "scotland"
    "northern_ireland"
)

REGION_NAMES=(
    "London"
    "South East"
    "South West"
    "East of England"
    "East Midlands"
    "West Midlands"
    "Yorkshire and the Humber"
    "North West"
    "North East"
    "Wales"
    "Scotland"
    "Northern Ireland"
)

# Parse arguments
PHASE="${1:-all}"
REGION_FILTER="${2:-}"

usage() {
    echo "Usage: $0 [phase] [region]"
    echo ""
    echo "Phases:"
    echo "  all        Run all phases (default)"
    echo "  places     Phase 1: Generate uk_places.csv"
    echo "  venues     Phase 2: Generate venue batches"
    echo "  merge      Phase 3: Validate and merge"
    echo "  stats      Run stats only"
    echo ""
    echo "Options:"
    echo "  region     For 'venues' phase, run only this region (e.g., 'north_east')"
    echo ""
    echo "Examples:"
    echo "  $0                    # Run full pipeline"
    echo "  $0 places             # Phase 1 only"
    echo "  $0 venues north_east  # Phase 2 for North East only"
    echo "  $0 merge              # Phase 3 only"
    echo "  $0 stats              # Stats report only"
    exit 1
}

if [[ "$PHASE" == "help" || "$PHASE" == "-h" || "$PHASE" == "--help" ]]; then
    usage
fi

# ─── Phase 1: Generate Places ───────────────────────────────────────────────

run_phase1() {
    log "Phase 1: Generating uk_places.csv"
    log "Reading prompt from prompts/01_generate_places.md"

    local prompt
    prompt=$(cat prompts/01_generate_places.md)

    claude --print -p "$prompt" --allowedTools "WebSearch,WebFetch,Read,Write,Edit,Bash" \
        > /dev/null 2>&1

    if [[ -f output/uk_places.csv ]]; then
        success "uk_places.csv created"
        log "Validating..."
        if python3 scripts/validate_places.py output/uk_places.csv; then
            success "Phase 1 complete - places validated"
        else
            warn "Phase 1 complete with validation warnings"
        fi
    else
        error "Phase 1 failed - uk_places.csv not created"
        exit 1
    fi
}

# ─── Phase 2: Generate Venues (per region) ──────────────────────────────────

run_phase2_region() {
    local region_id="$1"
    local region_name="$2"

    log "Phase 2: Generating venues for ${region_name} (${region_id})"

    local prompt_template
    prompt_template=$(cat prompts/02_generate_venues.md)

    # Replace placeholders
    local prompt
    prompt="${prompt_template//\{REGION_NAME\}/$region_name}"
    prompt="${prompt//\{REGION_ID\}/$region_id}"

    claude --print -p "$prompt" --allowedTools "WebSearch,WebFetch,Read,Write,Edit,Bash" \
        > /dev/null 2>&1

    local output_file="output/batches/venues_${region_id}.csv"
    if [[ -f "$output_file" ]]; then
        local count
        count=$(tail -n +2 "$output_file" | wc -l | tr -d ' ')
        success "${region_name}: ${count} venues written to ${output_file}"
    else
        warn "${region_name}: No output file created"
    fi
}

run_phase2() {
    log "Phase 2: Generating venues for all regions"

    if [[ ! -f output/uk_places.csv ]]; then
        error "uk_places.csv not found. Run phase 1 first."
        exit 1
    fi

    if [[ -n "$REGION_FILTER" ]]; then
        # Run single region
        local found=false
        for i in "${!REGIONS[@]}"; do
            if [[ "${REGIONS[$i]}" == "$REGION_FILTER" ]]; then
                run_phase2_region "${REGIONS[$i]}" "${REGION_NAMES[$i]}"
                found=true
                break
            fi
        done
        if [[ "$found" == "false" ]]; then
            error "Unknown region: $REGION_FILTER"
            echo "Valid regions: ${REGIONS[*]}"
            exit 1
        fi
    else
        # Run all regions sequentially
        for i in "${!REGIONS[@]}"; do
            run_phase2_region "${REGIONS[$i]}" "${REGION_NAMES[$i]}"
        done
    fi

    # Validate all batches
    log "Validating venue batches..."
    if python3 scripts/validate_venues.py output/batches/; then
        success "Phase 2 complete - all batches validated"
    else
        warn "Phase 2 complete with validation warnings"
    fi
}

# ─── Phase 3: Validate and Merge ────────────────────────────────────────────

run_phase3() {
    log "Phase 3: Merging and deduplicating venues"

    local batch_count
    batch_count=$(ls -1 output/batches/venues_*.csv 2>/dev/null | wc -l | tr -d ' ')

    if [[ "$batch_count" -eq 0 ]]; then
        error "No batch files found. Run phase 2 first."
        exit 1
    fi

    log "Found ${batch_count} batch file(s)"

    # Validate
    log "Validating batches..."
    python3 scripts/validate_venues.py output/batches/ || true

    # Merge
    log "Merging batches..."
    python3 scripts/merge_venue_batches.py

    # Deduplicate
    log "Deduplicating..."
    python3 scripts/deduplicate.py output/uk_runner_venues.csv

    # Final validation
    log "Final validation..."
    python3 scripts/validate_venues.py output/uk_runner_venues.csv || true

    success "Phase 3 complete"
}

# ─── Stats ───────────────────────────────────────────────────────────────────

run_stats() {
    if [[ ! -f output/uk_places.csv ]] || [[ ! -f output/uk_runner_venues.csv ]]; then
        error "Missing output files. Run the full pipeline first."
        exit 1
    fi
    python3 scripts/stats.py
}

# ─── Main ────────────────────────────────────────────────────────────────────

log "Claude Venue Search Pipeline"
log "Phase: ${PHASE}"
echo ""

case "$PHASE" in
    all)
        run_phase1
        echo ""
        run_phase2
        echo ""
        run_phase3
        echo ""
        run_stats
        ;;
    places)
        run_phase1
        ;;
    venues)
        run_phase2
        ;;
    merge)
        run_phase3
        ;;
    stats)
        run_stats
        ;;
    *)
        error "Unknown phase: $PHASE"
        usage
        ;;
esac

echo ""
success "Done!"
