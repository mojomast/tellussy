"""Tests for the builder module — placing buildings, advancing eras, resources."""

import pytest
from tell.grid import Grid
from tell.builder import Builder, BuilderState
from tell.buildings import BuildingType, Culture, ERA_NAMES


class TestBuilderState:
    def test_default_state(self):
        state = BuilderState()
        assert state.era_index == 0
        assert state.turn == 0
        assert state.population == 10
        assert state.food == 20
        assert state.materials == 15
        assert state.finished is False

    def test_serialization_roundtrip(self):
        state = BuilderState(
            era_index=2, turn=50, population=20, food=10,
            materials=5, wealth=8, morale=3,
            culture=Culture.RELIGIOUS,
        )
        data = state.to_dict()
        restored = BuilderState.from_dict(data)
        assert restored.era_index == 2
        assert restored.turn == 50
        assert restored.culture == Culture.RELIGIOUS


class TestBuilder:
    def test_era_name(self):
        grid = Grid(10, 5)
        builder = Builder(grid)
        assert builder.era_name == "Neolithic"

    def test_can_build_house(self):
        grid = Grid(10, 5)
        builder = Builder(grid)
        assert builder.can_build(BuildingType.HOUSE) is True

    def test_cannot_build_expensive_without_resources(self):
        grid = Grid(10, 5)
        state = BuilderState(population=0, materials=0, wealth=0)
        builder = Builder(grid, state)
        assert builder.can_build(BuildingType.TEMPLE) is False

    def test_place_building(self):
        grid = Grid(10, 5)
        builder = Builder(grid)
        result = builder.place_building(3, 2, BuildingType.HOUSE)
        assert result is True
        cell = grid.get_cell(3, 2)
        assert cell.layers[0].building is not None
        assert cell.layers[0].building.building_type == BuildingType.HOUSE

    def test_place_building_deducts_cost(self):
        grid = Grid(10, 5)
        builder = Builder(grid)
        initial_mats = builder.state.materials
        builder.place_building(3, 2, BuildingType.HOUSE)
        assert builder.state.materials < initial_mats

    def test_house_increases_population(self):
        grid = Grid(10, 5)
        builder = Builder(grid)
        initial_pop = builder.state.population
        builder.place_building(3, 2, BuildingType.HOUSE)
        # House costs 0 pop but adds 2
        assert builder.state.population >= initial_pop + 1

    def test_cannot_place_on_occupied(self):
        grid = Grid(10, 5)
        builder = Builder(grid)
        builder.place_building(3, 2, BuildingType.HOUSE)
        result = builder.place_building(3, 2, BuildingType.TEMPLE)
        assert result is False

    def test_dismantle(self):
        grid = Grid(10, 5)
        builder = Builder(grid)
        builder.place_building(3, 2, BuildingType.HOUSE)
        result = builder.demolish(3, 2)
        assert result is True
        cell = grid.get_cell(3, 2)
        assert cell.layers[0].building is None

    def test_dismantle_refunds_materials(self):
        grid = Grid(10, 5)
        builder = Builder(grid)
        initial_mats = builder.state.materials
        builder.place_building(3, 2, BuildingType.TEMPLE)
        mats_after_build = builder.state.materials
        builder.demolish(3, 2)
        # Should have gotten half materials back
        assert builder.state.materials > mats_after_build

    def test_advance_era(self):
        grid = Grid(10, 5)
        builder = Builder(grid)
        builder.place_building(3, 2, BuildingType.TEMPLE)
        result = builder.advance_era()
        assert result is True
        assert builder.state.era_index == 1
        assert builder.era_name == "Chalcolithic"
        # Temple should now be sealed as residue
        cell = grid.get_cell(3, 2)
        assert cell.layers[0].residue == "*"

    def test_advance_era_gives_bonus(self):
        grid = Grid(10, 5)
        builder = Builder(grid)
        initial_food = builder.state.food
        builder.advance_era()
        assert builder.state.food > initial_food

    def test_collapse(self):
        grid = Grid(10, 5)
        builder = Builder(grid)
        reason = builder.collapse()
        assert reason != ""
        assert builder.state.finished is True

    def test_process_turn(self):
        grid = Grid(10, 5)
        builder = Builder(grid, rng=__import__("random").Random(42))
        event = builder.process_turn()
        assert builder.state.turn == 1
        # With seed 42, we can check if event happened or not

    def test_process_turn_generates_materials(self):
        grid = Grid(10, 5)
        builder = Builder(grid, rng=__import__("random").Random(42))
        initial_mats = builder.state.materials
        builder.process_turn()
        # Materials always increase (+1/turn)
        assert builder.state.materials > initial_mats

    def test_get_summary(self):
        grid = Grid(10, 5)
        builder = Builder(grid)
        summary = builder.get_summary()
        assert "era" in summary
        assert "population" in summary
        assert "food" in summary

    def test_is_finished_initially_false(self):
        grid = Grid(10, 5)
        builder = Builder(grid)
        assert builder.is_finished is False

    def test_full_era_cycle(self):
        """Test advancing through all eras."""
        grid = Grid(10, 5)
        builder = Builder(grid)
        for i in range(len(ERA_NAMES) - 1):
            builder.place_building(i, 0, BuildingType.HOUSE)
            builder.advance_era()
        # Last advance should trigger collapse
        reason = builder.collapse()
        assert builder.state.finished is True
