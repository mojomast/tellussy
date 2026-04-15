"""Shared grid with depth stacks — the core data structure.

Each cell stores multiple layers (one per era). When an era advances,
the current layer is 'sealed' and building on top begins a new layer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from tell.buildings import Building, BuildingType, RESIDUE_SYMBOLS


@dataclass
class CellLayer:
    """One layer within a cell's depth stack."""
    era_index: int
    building: Optional[Building] = None
    residue: Optional[str] = None       # Residue symbol after sealing
    excavated: bool = False              # Whether excavator has revealed this layer
    disturbed: bool = False              # Whether excavation disturbed this layer

    @property
    def display_char(self) -> str:
        """What to show for this layer (excavator view)."""
        if not self.excavated:
            return "?"
        if self.residue is not None:
            return self.residue
        if self.building is not None:
            return self.building.symbol
        return "."


@dataclass
class Cell:
    """A single grid cell with a depth stack of layers."""
    x: int
    y: int
    layers: list[CellLayer] = field(default_factory=list)

    def top_layer(self) -> Optional[CellLayer]:
        """Return the topmost (most recent) layer, or None."""
        if self.layers:
            return self.layers[-1]
        return None

    def current_era_layer(self, era_index: int) -> Optional[CellLayer]:
        """Find a layer for a given era index."""
        for layer in self.layers:
            if layer.era_index == era_index:
                return layer
        return None

    def ensure_layer(self, era_index: int) -> CellLayer:
        """Get or create a layer for the given era."""
        layer = self.current_era_layer(era_index)
        if layer is None:
            layer = CellLayer(era_index=era_index)
            self.layers.append(layer)
        return layer

    @property
    def depth(self) -> int:
        """Number of layers in this cell."""
        return len(self.layers)

    def place_building(self, building: Building) -> bool:
        """Place a building on the current era's layer. Returns True on success."""
        layer = self.ensure_layer(building.era_index)
        if layer.building is not None:
            return False  # Already occupied
        layer.building = building
        return True

    def seal(self, era_index: int) -> None:
        """Seal a layer — convert building to residue."""
        layer = self.current_era_layer(era_index)
        if layer is not None and layer.building is not None:
            layer.residue = layer.building.residue_symbol
            layer.building = None  # Building is now buried residue


class Grid:
    """The shared game grid with depth stacks per cell."""

    def __init__(self, width: int = 30, height: int = 20) -> None:
        self.width = width
        self.height = height
        # Initialize grid with empty cells
        self.cells: list[list[Cell]] = [
            [Cell(x=x, y=y) for x in range(width)]
            for y in range(height)
        ]

    def get_cell(self, x: int, y: int) -> Cell:
        """Get cell at coordinates. Raises IndexError if out of bounds."""
        if x < 0 or x >= self.width or y < 0 or y >= self.height:
            raise IndexError(f"Cell ({x}, {y}) out of bounds")
        return self.cells[y][x]

    def in_bounds(self, x: int, y: int) -> bool:
        """Check if coordinates are within grid bounds."""
        return 0 <= x < self.width and 0 <= y < self.height

    def place_building(self, x: int, y: int, building: Building) -> bool:
        """Place a building at the given coordinates."""
        if not self.in_bounds(x, y):
            return False
        cell = self.get_cell(x, y)
        return cell.place_building(building)

    def seal_era(self, era_index: int) -> None:
        """Seal all cells for the given era — buildings become residues."""
        for row in self.cells:
            for cell in row:
                cell.seal(era_index)

    def builder_view(self, era_index: int) -> list[list[str]]:
        """Get the builder's view of the grid for a given era."""
        result: list[list[str]] = []
        for row in self.cells:
            row_chars: list[str] = []
            for cell in row:
                layer = cell.current_era_layer(era_index)
                if layer is not None and layer.building is not None:
                    row_chars.append(layer.building.symbol)
                else:
                    row_chars.append(".")
            result.append(row_chars)
        return result

    def excavator_surface(self) -> list[list[str]]:
        """Get the excavator's view — topsoil only (all dots)."""
        return [["." for _ in range(self.width)] for _ in range(self.height)]

    def excavator_view_at_depth(self, depth: int) -> list[list[str]]:
        """Get excavator view at a specific depth (0 = surface)."""
        result: list[list[str]] = []
        for row in self.cells:
            row_chars: list[str] = []
            for cell in row:
                if depth < cell.depth:
                    layer = cell.layers[-(depth + 1)]
                    row_chars.append(layer.display_char)
                else:
                    row_chars.append(".")
            result.append(row_chars)
        return result

    def max_depth(self) -> int:
        """Maximum depth across all cells."""
        return max((cell.depth for row in self.cells for cell in row), default=0)

    def to_dict(self) -> dict:
        """Serialize grid to dict for save/load."""
        cells_data: list[list[dict]] = []
        for row in self.cells:
            row_data: list[dict] = []
            for cell in row:
                layers_data = []
                for layer in cell.layers:
                    ld: dict = {
                        "era_index": layer.era_index,
                        "excavated": layer.excavated,
                        "disturbed": layer.disturbed,
                    }
                    if layer.building is not None:
                        ld["building"] = {
                            "type": layer.building.building_type.value,
                            "era_index": layer.building.era_index,
                            "culture": layer.building.culture.value,
                        }
                    if layer.residue is not None:
                        ld["residue"] = layer.residue
                    layers_data.append(ld)
                row_data.append({"x": cell.x, "y": cell.y, "layers": layers_data})
            cells_data.append(row_data)
        return {"width": self.width, "height": self.height, "cells": cells_data}

    @classmethod
    def from_dict(cls, data: dict) -> Grid:
        """Deserialize grid from dict."""
        grid = cls(width=data["width"], height=data["height"])
        for y, row_data in enumerate(data["cells"]):
            for x, cell_data in enumerate(row_data):
                cell = grid.cells[y][x]
                for ld in cell_data["layers"]:
                    building = None
                    if "building" in ld:
                        bd = ld["building"]
                        building = Building(
                            building_type=BuildingType(bd["type"]),
                            era_index=bd["era_index"],
                            culture=Culture(bd.get("culture", "agrarian")),
                        )
                    layer = CellLayer(
                        era_index=ld["era_index"],
                        building=building,
                        residue=ld.get("residue"),
                        excavated=ld.get("excavated", False),
                        disturbed=ld.get("disturbed", False),
                    )
                    cell.layers.append(layer)
        return grid


# Need Culture import for deserialization
from tell.buildings import Culture
