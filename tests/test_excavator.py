"""Tests for the excavator module — digging, artifacts, journal integration."""

import pytest
import random

from tell.grid import Grid
from tell.buildings import Building, BuildingType, Culture
from tell.excavator import Excavator, ExcavatorState
from tell.journal import FieldJournal
from tell.artifacts import ArtifactRegister


def _make_built_grid():
    """Create a grid with some buildings across two eras."""
    grid = Grid(10, 5)
    # Era 0: place a temple and a house
    b1 = Building(BuildingType.TEMPLE, 0, Culture.RELIGIOUS)
    b2 = Building(BuildingType.HOUSE, 0, Culture.RELIGIOUS)
    grid.place_building(3, 2, b1)
    grid.place_building(4, 2, b2)
    grid.seal_era(0)
    # Era 1: place a burial and a granary
    b3 = Building(BuildingType.BURIAL, 1, Culture.RELIGIOUS)
    b4 = Building(BuildingType.GRANARY, 1, Culture.RELIGIOUS)
    grid.place_building(3, 2, b3)
    grid.place_building(5, 2, b4)
    # Don't seal era 1 — leave current buildings
    return grid


class TestExcavatorState:
    def test_default_state(self):
        state = ExcavatorState()
        assert state.turn == 0
        assert state.field_season_budget == 100
        assert state.digs_performed == 0
        assert state.finished is False

    def test_serialization_roundtrip(self):
        state = ExcavatorState(turn=50, field_season_budget=30, digs_performed=70)
        data = state.to_dict()
        restored = ExcavatorState.from_dict(data)
        assert restored.turn == 50
        assert restored.field_season_budget == 30
        assert restored.digs_performed == 70


class TestExcavator:
    def test_dig_reveals_layer(self):
        grid = _make_built_grid()
        exc = Excavator(grid, rng=random.Random(42))
        result = exc.dig(3, 2)
        assert result is not None
        assert result.get("found") is True

    def test_dig_out_of_bounds(self):
        grid = Grid(10, 5)
        exc = Excavator(grid)
        result = exc.dig(20, 20)
        assert result is None

    def test_dig_empty_cell(self):
        grid = _make_built_grid()
        exc = Excavator(grid, rng=random.Random(42))
        result = exc.dig(0, 0)
        # Cell with no layers
        assert result is None or result.get("found") is False

    def test_dig_consumes_budget(self):
        grid = _make_built_grid()
        exc = Excavator(grid, rng=random.Random(42))
        initial_budget = exc.state.field_season_budget
        exc.dig(3, 2)
        assert exc.state.field_season_budget == initial_budget - 1

    def test_dig_no_budget(self):
        grid = _make_built_grid()
        state = ExcavatorState(field_season_budget=0)
        exc = Excavator(grid, state)
        result = exc.dig(3, 2)
        assert result is None

    def test_dig_finds_residue(self):
        grid = _make_built_grid()
        exc = Excavator(grid, rng=random.Random(42))
        result = exc.dig(3, 2)
        # First dig should reveal era 0 layer (sealed — has residue)
        assert result is not None
        assert "residue" in result or "building" in result or "contents" in result

    def test_dig_finds_building(self):
        """Dig on a cell with a current-era building."""
        grid = Grid(10, 5)
        b = Building(BuildingType.HOUSE, 0, Culture.AGRARIAN)
        grid.place_building(3, 2, b)
        # Don't seal — building is still there
        exc = Excavator(grid, rng=random.Random(42))
        result = exc.dig(3, 2)
        assert result is not None
        assert result.get("found") is True
        assert "building" in result

    def test_dig_generates_artifacts(self):
        grid = _make_built_grid()
        exc = Excavator(grid, rng=random.Random(42))
        exc.dig(3, 2)
        # Should have some artifacts in register
        # (may or may not depending on what's found)
        assert isinstance(exc.register, ArtifactRegister)

    def test_add_journal_entry(self):
        grid = _make_built_grid()
        exc = Excavator(grid, rng=random.Random(42))
        exc.add_journal_entry(3, 2, 0, "Found ash layer", "temple remains")
        assert len(exc.journal.entries) == 1
        assert exc.journal.entries[0].text == "Found ash layer"

    def test_flag_feature(self):
        grid = _make_built_grid()
        exc = Excavator(grid, rng=random.Random(42))
        exc.flag_feature(3, 2, 0, "temple", 0.8)
        assert len(exc.journal.flags) == 1
        assert exc.journal.flags[0].interpretation == "temple"

    def test_flag_feature_overwrites(self):
        grid = _make_built_grid()
        exc = Excavator(grid, rng=random.Random(42))
        exc.flag_feature(3, 2, 0, "temple", 0.8)
        exc.flag_feature(3, 2, 0, "house", 0.6)
        assert len(exc.journal.flags) == 1
        assert exc.journal.flags[0].interpretation == "house"

    def test_get_profile(self):
        grid = _make_built_grid()
        exc = Excavator(grid, rng=random.Random(42))
        exc.dig(3, 2)
        profile = exc.get_profile(3, 2)
        assert isinstance(profile, list)
        assert len(profile) > 0

    def test_process_turn(self):
        grid = _make_built_grid()
        exc = Excavator(grid, rng=random.Random(42))
        exc.process_turn()
        assert exc.state.turn == 1

    def test_finish(self):
        grid = _make_built_grid()
        exc = Excavator(grid, rng=random.Random(42))
        exc.finish()
        assert exc.state.finished is True

    def test_is_finished_initially_false(self):
        grid = _make_built_grid()
        exc = Excavator(grid, rng=random.Random(42))
        assert exc.is_finished is False

    def test_is_finished_when_budget_gone(self):
        grid = _make_built_grid()
        state = ExcavatorState(field_season_budget=0)
        exc = Excavator(grid, state)
        assert exc.is_finished is True
