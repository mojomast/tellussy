# TELL — The Mound: Builder & Excavator

A two-phase archaeological game where you **build** an ancient settlement and then **excavate** your own ruins on the same site. Your past building decisions become the archaeological record your future self must decode.

## Overview

**Phase 1 — The Builder:** Place buildings (temples, houses, granaries, kilns, walls, burials, wells, markets) across multiple eras. When you advance to a new era, your current buildings are sealed underground and leave behind residues — ash from temples, slag from kilns, grave goods from burials. Build for 3-5 eras, then your civilization falls.

**Phase 2 — The Excavator:** Millennia later, you return to the same site. The grid shows only topsoil. Dig cells to reveal buried layers, encounter artifacts, and maintain a field journal with your interpretations. The catch: you're interpreting your own past building choices, and ambiguities abound. Is that ash layer a ritual burning or a city fire? Are those weapons a warrior grave or a temple offering?

**Scoring:** You're scored on chronological accuracy, feature identification, narrative quality, and excavation care — maximum 100 points.

## Installation

```bash
# Clone or download the project
cd builds/tell

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# Install in development mode
pip install -e .

# Or just run directly
python -m tell
```

## Usage

```bash
# Start a new game
tell

# Start with a specific random seed
tell --seed 42

# Load a saved game
tell --load tell_save.json

# View field journal
tell --journal

# Show help
tell --help

# Run as module
python -m tell
```

## In-Game Controls

### Phase 1 — Builder

| Key | Action |
|-----|--------|
| Arrow Keys | Move cursor |
| B | Build (auto-selects first affordable building) |
| D | Demolish building |
| E | Advance era (seals current layer) |
| V | View current era summary |
| S | Save game |
| Q | Quit builder & collapse civilization |

### Phase 2 — Excavator

| Key | Action |
|-----|--------|
| Arrow Keys | Move cursor |
| X | Dig (reveal next layer) |
| J | Add journal entry |
| F | Flag feature (interpretation) |
| R | View artifact register |
| V | View vertical profile |
| S | Save game |
| Q | Finish excavation & see score |

## Architecture

```
src/tell/
├── __init__.py        # Package init with version
├── __main__.py        # python -m support
├── cli.py             # CLI entry point & curses game loop
├── game.py            # Core game controller & phase transitions
├── grid.py            # Shared grid with depth stacks per cell
├── builder.py         # Phase 1: building mechanics & resource management
├── excavator.py       # Phase 2: digging, artifacts, journal integration
├── buildings.py       # Building types, symbols, residues, costs
├── artifacts.py       # Artifact generation from building residues
├── events.py          # Random era events (drought, raid, festival)
├── interpreter.py     # Scoring: compare interpretation vs reality
├── journal.py         # Field journal management
├── display.py         # curses rendering for both phases
└── save_load.py       # JSON persistence
```

### Key Design Decisions

- **Grid with Depth Stacks:** Each cell stores multiple `CellLayer` objects, one per era. This models archaeological stratigraphy naturally — deeper layers are older.

- **Residue System:** When an era advances, buildings are sealed and converted to residue symbols. This creates the "interpretation gap" — residues are ambiguous clues, not direct building labels.

- **Two-Phase Scoring:** The game scores you on how accurately your excavation interpretations match what you actually built. This creates a unique tension: build for legibility (easy excavation) vs. build for drama (interesting but ambiguous ruins).

- **Zero External Dependencies:** Only uses Python stdlib (curses, json, random, dataclasses, enum, textwrap). No pip installs needed beyond the package itself.

## Building Types & Residues

| Building | Symbol | Residue | Residue Symbol | Key Artifacts |
|----------|--------|---------|----------------|---------------|
| Temple | T | ash/offerings | * | figurines, incense burners |
| House | H | charcoal/hearth | ~ | pottery, tools |
| Granary | G | seeds/pottery | o | storage jars, grain |
| Kiln | K | slag | % | pottery fragments, wasters |
| Wall | W | stone rubble | # | dressed stone, mortar |
| Burial | B | grave goods | + | weapons, jewelry |
| Well | I | mineral deposits | = | rope marks, buckets |
| Market | M | scattered goods | $ | coins, weights |

## License

MIT
