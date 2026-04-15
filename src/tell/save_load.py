"""JSON save/load persistence."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from tell.grid import Grid
from tell.builder import BuilderState
from tell.excavator import ExcavatorState
from tell.journal import FieldJournal
from tell.artifacts import ArtifactRegister


def save_game(
    path: str | Path,
    grid: Grid,
    phase: str,  # "builder" or "excavator"
    builder_state: Optional[BuilderState] = None,
    excavator_state: Optional[ExcavatorState] = None,
    journal: Optional[FieldJournal] = None,
    register: Optional[ArtifactRegister] = None,
) -> None:
    """Save the game state to a JSON file."""
    data: dict = {
        "version": "1.0.0",
        "phase": phase,
        "grid": grid.to_dict(),
    }

    if builder_state is not None:
        data["builder_state"] = builder_state.to_dict()
    if excavator_state is not None:
        data["excavator_state"] = excavator_state.to_dict()
    if journal is not None:
        data["journal"] = journal.to_dict()
    if register is not None:
        data["register"] = register.to_dict()

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_game(path: str | Path) -> dict:
    """Load game state from a JSON file. Returns raw dict for caller to parse."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def restore_game(data: dict) -> dict:
    """Restore game objects from saved data dict.

    Returns dict with keys: grid, phase, builder_state, excavator_state, journal, register
    """
    result: dict = {"phase": data.get("phase", "builder")}

    result["grid"] = Grid.from_dict(data["grid"])

    if "builder_state" in data:
        result["builder_state"] = BuilderState.from_dict(data["builder_state"])
    else:
        result["builder_state"] = None

    if "excavator_state" in data:
        result["excavator_state"] = ExcavatorState.from_dict(data["excavator_state"])
    else:
        result["excavator_state"] = None

    if "journal" in data:
        result["journal"] = FieldJournal.from_dict(data["journal"])
    else:
        result["journal"] = None

    if "register" in data:
        result["register"] = ArtifactRegister.from_dict(data["register"])
    else:
        result["register"] = None

    return result
