"""Building types, symbols, residues, and artifact signatures."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List


class BuildingType(Enum):
    """Types of buildings that can be placed on the grid."""
    TEMPLE = "temple"
    HOUSE = "house"
    GRANARY = "granary"
    KILN = "kiln"
    WALL = "wall"
    BURIAL = "burial"
    WELL = "well"
    MARKET = "market"


# Display symbols for each building type on the grid
BUILDING_SYMBOLS: dict[BuildingType, str] = {
    BuildingType.TEMPLE: "T",
    BuildingType.HOUSE: "H",
    BuildingType.GRANARY: "G",
    BuildingType.KILN: "K",
    BuildingType.WALL: "W",
    BuildingType.BURIAL: "B",
    BuildingType.WELL: "I",
    BuildingType.MARKET: "M",
}

# Residue symbols left behind when a building layer is sealed
RESIDUE_SYMBOLS: dict[BuildingType, str] = {
    BuildingType.TEMPLE: "*",
    BuildingType.KILN: "%",
    BuildingType.BURIAL: "+",
    BuildingType.HOUSE: "~",
    BuildingType.GRANARY: "o",
    BuildingType.WALL: "#",
    BuildingType.WELL: "=",
    BuildingType.MARKET: "$",
}

# Descriptive names for residues
RESIDUE_NAMES: dict[BuildingType, str] = {
    BuildingType.TEMPLE: "ash/offerings",
    BuildingType.KILN: "slag",
    BuildingType.BURIAL: "grave goods",
    BuildingType.HOUSE: "charcoal/hearth",
    BuildingType.GRANARY: "seeds/pottery",
    BuildingType.WALL: "stone rubble",
    BuildingType.WELL: "mineral deposits",
    BuildingType.MARKET: "scattered goods",
}

# Key artifacts associated with each building type
BUILDING_ARTIFACTS: dict[BuildingType, List[str]] = {
    BuildingType.TEMPLE: ["figurines", "incense burners", "ritual vessels", "cult statues"],
    BuildingType.HOUSE: ["pottery", "tools", "jewelry", "cooking implements", "loom weights"],
    BuildingType.GRANARY: ["storage jars", "grain impressions", "silo linings", "pestles"],
    BuildingType.KILN: ["pottery fragments", "mold debris", "wasters", "fired bricks"],
    BuildingType.WALL: ["dressed stone", "mortar", "defensive implements", "foundation deposits"],
    BuildingType.BURIAL: ["weapons", "jewelry", "vessels", "personal ornaments", "ceramic figurines"],
    BuildingType.WELL: ["rope marks", "bucket fragments", "water vessels", "stone lining"],
    BuildingType.MARKET: ["coins", "weights", "diverse pottery", "foreign goods", "seals"],
}

# Build cost for each building type (population, materials)
BUILD_COST: dict[BuildingType, dict[str, int]] = {
    BuildingType.TEMPLE: {"population": 3, "materials": 10, "wealth": 5},
    BuildingType.HOUSE: {"population": 0, "materials": 3, "wealth": 0},
    BuildingType.GRANARY: {"population": 1, "materials": 5, "wealth": 0},
    BuildingType.KILN: {"population": 2, "materials": 6, "wealth": 1},
    BuildingType.WALL: {"population": 2, "materials": 8, "wealth": 0},
    BuildingType.BURIAL: {"population": 1, "materials": 4, "wealth": 3},
    BuildingType.WELL: {"population": 1, "materials": 5, "wealth": 0},
    BuildingType.MARKET: {"population": 2, "materials": 4, "wealth": 2},
}

# Era names for the building phase
ERA_NAMES = [
    "Neolithic",
    "Chalcolithic",
    "Bronze Age",
    "Iron Age",
    "Classical",
]

# Cultural orientation choices
class Culture(Enum):
    MILITARISTIC = "militaristic"
    TRADING = "trading"
    RELIGIOUS = "religious"
    AGRARIAN = "agrarian"

# Cultural artifact modifiers — add extra artifacts based on culture
CULTURE_ARTIFACTS: dict[Culture, List[str]] = {
    Culture.MILITARISTIC: ["weapons", "armor fragments", "shield bosses", "spear points"],
    Culture.TRADING: ["foreign pottery", "amphora handles", "seal impressions", "exotic beads"],
    Culture.RELIGIOUS: ["iconography", "votive offerings", "sacred symbols", "prayer figurines"],
    Culture.AGRARIAN: ["sickles", "plow parts", "grain storage", "irrigation tokens"],
}

# Collapse reasons when civilization falls
COLLAPSE_REASONS = [
    "a devastating flood swept through the settlement",
    "a great fire consumed the city",
    "invading armies conquered and razed the settlement",
    "the people abandoned the city after prolonged drought",
    "an earthquake shattered the buildings",
    "plague decimated the population",
]


@dataclass
class Building:
    """A placed building on the grid."""
    building_type: BuildingType
    era_index: int
    culture: Culture = Culture.AGRARIAN

    @property
    def symbol(self) -> str:
        return BUILDING_SYMBOLS[self.building_type]

    @property
    def residue_symbol(self) -> str:
        return RESIDUE_SYMBOLS[self.building_type]

    @property
    def residue_name(self) -> str:
        return RESIDUE_NAMES[self.building_type]

    @property
    def artifacts(self) -> List[str]:
        base = list(BUILDING_ARTIFACTS[self.building_type])
        extra = CULTURE_ARTIFACTS.get(self.culture, [])
        return base + extra[:2]

    @property
    def cost(self) -> dict[str, int]:
        return dict(BUILD_COST[self.building_type])


def symbol_to_building_type(symbol: str) -> BuildingType | None:
    """Convert a display symbol back to a BuildingType, if possible."""
    for bt, sym in BUILDING_SYMBOLS.items():
        if sym == symbol:
            return bt
    return None


def residue_to_building_type(residue: str) -> BuildingType | None:
    """Convert a residue symbol back to a BuildingType, if possible."""
    for bt, sym in RESIDUE_SYMBOLS.items():
        if sym == residue:
            return bt
    return None
