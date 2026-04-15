"""Core game loop and phase transitions."""

from __future__ import annotations

import random
from enum import Enum
from typing import Optional

from tell.grid import Grid
from tell.builder import Builder, BuilderState
from tell.excavator import Excavator, ExcavatorState
from tell.journal import FieldJournal
from tell.artifacts import ArtifactRegister
from tell.interpreter import compute_final_score, ScoreBreakdown
from tell.save_load import save_game, load_game, restore_game


class GamePhase(Enum):
    BUILDER = "builder"
    EXCAVATOR = "excavator"
    SCORING = "scoring"
    FINISHED = "finished"


class Game:
    """Top-level game controller managing both phases."""

    def __init__(
        self,
        grid: Grid | None = None,
        seed: int | None = None,
    ) -> None:
        self.grid = grid or Grid()
        self.rng = random.Random(seed)
        self.phase = GamePhase.BUILDER
        self.builder: Builder = Builder(self.grid, rng=self.rng)
        self.excavator: Excavator | None = None
        self.score: ScoreBreakdown | None = None
        self.seed = seed

    def transition_to_excavator(self) -> None:
        """Transition from builder phase to excavator phase.

        This seals the final era and prepares the grid for excavation.
        """
        if not self.builder.state.finished:
            self.builder.collapse()

        # Reset all cells to unexcavated
        for row in self.grid.cells:
            for cell in row:
                for layer in cell.layers:
                    layer.excavated = False

        self.excavator = Excavator(
            self.grid,
            journal=FieldJournal(),
            register=ArtifactRegister(),
            rng=self.rng,
        )
        self.phase = GamePhase.EXCAVATOR

    def finish_excavation(self) -> ScoreBreakdown:
        """End excavation and compute final score."""
        if self.excavator is None:
            raise RuntimeError("Cannot score without excavation phase")

        self.excavator.finish()
        self.score = compute_final_score(
            self.grid,
            self.excavator.journal,
            self.excavator.state,
        )
        self.phase = GamePhase.SCORING
        return self.score

    def save(self, path: str) -> None:
        """Save the current game state."""
        save_game(
            path=path,
            grid=self.grid,
            phase=self.phase.value,
            builder_state=self.builder.state,
            excavator_state=self.excavator.state if self.excavator else None,
            journal=self.excavator.journal if self.excavator else None,
            register=self.excavator.register if self.excavator else None,
        )

    @classmethod
    def load(cls, path: str, seed: int | None = None) -> Game:
        """Load a saved game."""
        data = load_game(path)
        restored = restore_game(data)

        game = cls(grid=restored["grid"], seed=seed)
        game.phase = GamePhase(restored["phase"])

        if restored["builder_state"] is not None:
            game.builder = Builder(game.grid, restored["builder_state"], game.rng)

        if restored["excavator_state"] is not None:
            journal = restored.get("journal") or FieldJournal()
            register = restored.get("register") or ArtifactRegister()
            game.excavator = Excavator(
                game.grid, restored["excavator_state"],
                journal, register, game.rng,
            )

        return game

    def get_phase_name(self) -> str:
        """Get human-readable phase name."""
        names = {
            GamePhase.BUILDER: "Building Phase",
            GamePhase.EXCAVATOR: "Excavation Phase",
            GamePhase.SCORING: "Scoring",
            GamePhase.FINISHED: "Game Over",
        }
        return names.get(self.phase, "Unknown")
