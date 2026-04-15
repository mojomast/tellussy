"""Phase 2: Excavator mechanics.

Dig cells, reveal layers, collect artifacts, maintain journal.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Optional

from tell.buildings import (
    Building,
    BuildingType,
    RESIDUE_SYMBOLS,
    BUILDING_ARTIFACTS,
    residue_to_building_type,
    symbol_to_building_type,
    Culture,
)
from tell.grid import Grid, CellLayer
from tell.artifacts import Artifact, ArtifactRegister, generate_context_artifacts
from tell.journal import FieldJournal, JournalEntry, FeatureFlag


@dataclass
class ExcavatorState:
    """State of the excavation phase."""
    turn: int = 0
    max_turns: int = 250
    field_season_budget: int = 100  # dig actions remaining
    digs_performed: int = 0
    cells_excavated: int = 0
    total_disturbances: int = 0
    finished: bool = False

    def to_dict(self) -> dict:
        return {
            "turn": self.turn,
            "max_turns": self.max_turns,
            "field_season_budget": self.field_season_budget,
            "digs_performed": self.digs_performed,
            "cells_excavated": self.cells_excavated,
            "total_disturbances": self.total_disturbances,
            "finished": self.finished,
        }

    @classmethod
    def from_dict(cls, data: dict) -> ExcavatorState:
        return cls(
            turn=data["turn"],
            max_turns=data.get("max_turns", 250),
            field_season_budget=data.get("field_season_budget", 100),
            digs_performed=data.get("digs_performed", 0),
            cells_excavated=data.get("cells_excavated", 0),
            total_disturbances=data.get("total_disturbances", 0),
            finished=data.get("finished", False),
        )


class Excavator:
    """Manages the excavation phase of the game."""

    def __init__(
        self,
        grid: Grid,
        state: ExcavatorState | None = None,
        journal: FieldJournal | None = None,
        register: ArtifactRegister | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self.grid = grid
        self.state = state or ExcavatorState()
        self.journal = journal or FieldJournal()
        self.register = register or ArtifactRegister()
        self.rng = rng or random.Random()

    @property
    def is_finished(self) -> bool:
        return (
            self.state.finished
            or self.state.turn >= self.state.max_turns
            or self.state.field_season_budget <= 0
        )

    def dig(self, x: int, y: int) -> Optional[dict]:
        """Dig at a cell to reveal the next unexcavated layer.

        Returns info dict about what was found, or None if can't dig.
        """
        if not self.grid.in_bounds(x, y):
            return None
        if self.state.field_season_budget <= 0:
            return None

        cell = self.grid.get_cell(x, y)

        # Find the deepest unexcavated layer (dig from bottom up — oldest first)
        target_layer: Optional[CellLayer] = None
        target_depth: int = 0
        for i, layer in enumerate(cell.layers):
            if not layer.excavated:
                target_layer = layer
                target_depth = i
                break

        if target_layer is None:
            # Nothing to excavate here
            return {"found": False, "message": "Nothing to excavate at this cell."}

        # Mark as excavated
        target_layer.excavated = True
        self.state.digs_performed += 1
        self.state.field_season_budget -= 1

        # Chance of disturbance (careless digging)
        disturbed = self.rng.random() < 0.1  # 10% chance
        if disturbed:
            target_layer.disturbed = True
            self.state.total_disturbances += 1

        # What did we find?
        result: dict = {
            "found": True,
            "disturbed": disturbed,
            "depth": target_depth,
            "era_index": target_layer.era_index,
        }

        found_residue = target_layer.residue
        found_building = target_layer.building

        if found_residue is not None:
            bt = residue_to_building_type(found_residue)
            result["residue"] = found_residue
            result["residue_name"] = str(bt.value) if bt else "unknown"

            # Generate artifacts from residue
            if bt is not None:
                culture = self.rng.choice(list(Culture))
                artifacts = generate_context_artifacts(
                    bt, target_layer.era_index, culture,
                    x, y, target_depth, self.rng,
                )
                for a in artifacts:
                    self.register.add(a)
                result["artifacts"] = [a.name for a in artifacts]

        if found_building is not None:
            result["building"] = found_building.symbol
            result["building_type"] = found_building.building_type.value
            artifacts = generate_context_artifacts(
                found_building.building_type,
                found_building.era_index,
                found_building.culture,
                x, y, target_depth, self.rng,
            )
            for a in artifacts:
                self.register.add(a)
            result["artifacts"] = result.get("artifacts", []) + [a.name for a in artifacts]

        if found_residue is None and found_building is None:
            result["contents"] = "empty soil"

        self.state.cells_excavated += 1
        return result

    def add_journal_entry(
        self, x: int, y: int, depth: int, text: str, interpretation: str | None = None
    ) -> None:
        """Add a journal entry at the current position."""
        entry = JournalEntry(
            turn=self.state.turn,
            x=x, y=y, depth=depth,
            text=text,
            interpretation=interpretation,
        )
        self.journal.add_entry(entry)

    def flag_feature(
        self, x: int, y: int, depth: int, interpretation: str, confidence: float = 0.5
    ) -> None:
        """Flag a feature with an interpretation."""
        flag = FeatureFlag(
            x=x, y=y, depth=depth,
            interpretation=interpretation,
            confidence=confidence,
        )
        self.journal.add_flag(flag)

    def get_profile(self, x: int, y: int) -> list[dict]:
        """Get vertical profile at a cell — shows all excavated layers."""
        if not self.grid.in_bounds(x, y):
            return []

        cell = self.grid.get_cell(x, y)
        profile: list[dict] = []
        for i, layer in enumerate(cell.layers):
            if layer.excavated:
                entry = {
                    "depth": i,
                    "era_index": layer.era_index,
                    "disturbed": layer.disturbed,
                }
                if layer.residue:
                    entry["residue"] = layer.residue
                if layer.building:
                    entry["building"] = layer.building.symbol
                profile.append(entry)
            else:
                profile.append({"depth": i, "status": "undisturbed"})
        return profile

    def process_turn(self) -> None:
        """Process one turn of excavation."""
        self.state.turn += 1

    def finish(self) -> None:
        """End the excavation phase."""
        self.state.finished = True
