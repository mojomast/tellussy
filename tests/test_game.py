"""Tests for game module — phase transitions, save/load integration."""

import pytest
import random
import os
import tempfile

from tell.game import Game, GamePhase
from tell.grid import Grid
from tell.buildings import BuildingType, Culture
from tell.builder import BuilderState
from tell.excavator import ExcavatorState
from tell.journal import FieldJournal, FeatureFlag
from tell.save_load import save_game, load_game, restore_game


class TestGame:
    def test_new_game_starts_in_builder_phase(self):
        game = Game(seed=42)
        assert game.phase == GamePhase.BUILDER

    def test_builder_exists(self):
        game = Game(seed=42)
        assert game.builder is not None

    def test_excavator_none_initially(self):
        game = Game(seed=42)
        assert game.excavator is None

    def test_transition_to_excavator(self):
        game = Game(seed=42)
        game.builder.collapse()
        game.transition_to_excavator()
        assert game.phase == GamePhase.EXCAVATOR
        assert game.excavator is not None

    def test_finish_excavation(self):
        game = Game(seed=42)
        game.builder.collapse()
        game.transition_to_excavator()
        score = game.finish_excavation()
        assert score is not None
        assert 0 <= score.total <= 100
        assert game.phase == GamePhase.SCORING

    def test_finish_without_excavation_raises(self):
        game = Game(seed=42)
        with pytest.raises(RuntimeError):
            game.finish_excavation()

    def test_get_phase_name(self):
        game = Game(seed=42)
        assert game.get_phase_name() == "Building Phase"
        game.builder.collapse()
        game.transition_to_excavator()
        assert game.get_phase_name() == "Excavation Phase"

    def test_full_game_flow(self):
        """Test a complete game flow from building to scoring."""
        game = Game(seed=42)

        # Builder phase: place some buildings
        game.builder.place_building(3, 2, BuildingType.TEMPLE)
        game.builder.place_building(4, 2, BuildingType.HOUSE)
        game.builder.advance_era()
        game.builder.place_building(3, 2, BuildingType.BURIAL)
        game.builder.collapse()

        # Transition
        game.transition_to_excavator()

        # Excavator phase: dig and flag
        game.excavator.dig(3, 2)
        game.excavator.flag_feature(3, 2, 0, "temple", 0.9)
        game.excavator.add_journal_entry(3, 2, 0, "Ash layer found", "temple")
        game.excavator.narrative = "A religious site."

        # Score
        score = game.finish_excavation()
        assert score is not None
        assert score.total >= 0


class TestSaveLoad:
    def test_save_and_load_builder(self):
        game = Game(seed=42)
        game.builder.place_building(3, 2, BuildingType.TEMPLE)

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            path = f.name

        try:
            save_game(
                path,
                game.grid,
                "builder",
                builder_state=game.builder.state,
            )
            data = load_game(path)
            assert data["phase"] == "builder"
            restored = restore_game(data)
            assert restored["phase"] == "builder"
            assert restored["builder_state"] is not None
        finally:
            os.unlink(path)

    def test_save_and_load_excavator(self):
        game = Game(seed=42)
        game.builder.collapse()
        game.transition_to_excavator()
        game.excavator.dig(3, 2)

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            path = f.name

        try:
            game.save(path)
            loaded = Game.load(path, seed=42)
            assert loaded.phase == GamePhase.EXCAVATOR
            assert loaded.excavator is not None
        finally:
            os.unlink(path)

    def test_save_creates_file(self):
        game = Game(seed=42)

        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "save.json")
            game.save(path)
            assert os.path.exists(path)

    def test_load_nonexistent_raises(self):
        with pytest.raises(FileNotFoundError):
            Game.load("/nonexistent/path/save.json")


class TestGamePhase:
    def test_phase_values(self):
        assert GamePhase.BUILDER.value == "builder"
        assert GamePhase.EXCAVATOR.value == "excavator"
        assert GamePhase.SCORING.value == "scoring"
        assert GamePhase.FINISHED.value == "finished"
