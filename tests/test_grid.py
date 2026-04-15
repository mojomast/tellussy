"""Tests for the grid module — depth stacks, sealing, views."""

import pytest
from tell.grid import Grid, Cell, CellLayer
from tell.buildings import Building, BuildingType, Culture


class TestCellLayer:
    def test_default_display_char_unexcavated(self):
        layer = CellLayer(era_index=0)
        assert layer.display_char == "?"

    def test_display_char_with_building(self):
        b = Building(BuildingType.TEMPLE, 0)
        layer = CellLayer(era_index=0, building=b)
        layer.excavated = True
        assert layer.display_char == "T"

    def test_display_char_with_residue(self):
        layer = CellLayer(era_index=0, residue="*")
        layer.excavated = True
        assert layer.display_char == "*"

    def test_display_char_empty_excavated(self):
        layer = CellLayer(era_index=0)
        layer.excavated = True
        assert layer.display_char == "."

    def test_display_char_unexcavated_with_building(self):
        b = Building(BuildingType.HOUSE, 0)
        layer = CellLayer(era_index=0, building=b)
        assert layer.display_char == "?"


class TestCell:
    def test_empty_cell_has_no_layers(self):
        cell = Cell(x=0, y=0)
        assert cell.depth == 0
        assert cell.top_layer() is None

    def test_ensure_layer_creates_layer(self):
        cell = Cell(x=0, y=0)
        layer = cell.ensure_layer(0)
        assert layer.era_index == 0
        assert cell.depth == 1

    def test_ensure_layer_idempotent(self):
        cell = Cell(x=0, y=0)
        l1 = cell.ensure_layer(0)
        l2 = cell.ensure_layer(0)
        assert l1 is l2
        assert cell.depth == 1

    def test_place_building_success(self):
        cell = Cell(x=0, y=0)
        b = Building(BuildingType.HOUSE, 0)
        assert cell.place_building(b) is True
        layer = cell.top_layer()
        assert layer is not None and layer.building is not None
        assert layer.building.building_type == BuildingType.HOUSE

    def test_place_building_fails_if_occupied(self):
        cell = Cell(x=0, y=0)
        b1 = Building(BuildingType.HOUSE, 0)
        b2 = Building(BuildingType.TEMPLE, 0)
        assert cell.place_building(b1) is True
        assert cell.place_building(b2) is False

    def test_seal_converts_building_to_residue(self):
        cell = Cell(x=0, y=0)
        b = Building(BuildingType.TEMPLE, 0)
        cell.place_building(b)
        cell.seal(0)
        layer = cell.current_era_layer(0)
        assert layer is not None
        assert layer.building is None
        assert layer.residue == "*"

    def test_seal_empty_layer_does_nothing(self):
        cell = Cell(x=0, y=0)
        cell.ensure_layer(0)
        cell.seal(0)
        layer = cell.current_era_layer(0)
        assert layer is not None
        assert layer.building is None
        assert layer.residue is None

    def test_multiple_eras(self):
        cell = Cell(x=0, y=0)
        b1 = Building(BuildingType.TEMPLE, 0)
        b2 = Building(BuildingType.HOUSE, 1)
        cell.place_building(b1)
        cell.seal(0)
        cell.place_building(b2)
        assert cell.depth == 2
        assert cell.layers[0].residue == "*"
        assert cell.layers[1].building.building_type == BuildingType.HOUSE


class TestGrid:
    def test_grid_creation(self):
        grid = Grid(10, 5)
        assert grid.width == 10
        assert grid.height == 5

    def test_get_cell_valid(self):
        grid = Grid(10, 5)
        cell = grid.get_cell(3, 2)
        assert cell.x == 3
        assert cell.y == 2

    def test_get_cell_out_of_bounds(self):
        grid = Grid(10, 5)
        with pytest.raises(IndexError):
            grid.get_cell(10, 0)
        with pytest.raises(IndexError):
            grid.get_cell(0, 5)
        with pytest.raises(IndexError):
            grid.get_cell(-1, 0)

    def test_in_bounds(self):
        grid = Grid(10, 5)
        assert grid.in_bounds(0, 0) is True
        assert grid.in_bounds(9, 4) is True
        assert grid.in_bounds(10, 0) is False
        assert grid.in_bounds(-1, 0) is False

    def test_place_building(self):
        grid = Grid(10, 5)
        b = Building(BuildingType.HOUSE, 0)
        assert grid.place_building(3, 2, b) is True

    def test_place_building_out_of_bounds(self):
        grid = Grid(10, 5)
        b = Building(BuildingType.HOUSE, 0)
        assert grid.place_building(10, 0, b) is False

    def test_seal_era(self):
        grid = Grid(10, 5)
        b = Building(BuildingType.TEMPLE, 0)
        grid.place_building(5, 2, b)
        grid.seal_era(0)
        cell = grid.get_cell(5, 2)
        assert cell.layers[0].residue == "*"

    def test_builder_view(self):
        grid = Grid(10, 5)
        b = Building(BuildingType.HOUSE, 0)
        grid.place_building(3, 2, b)
        view = grid.builder_view(0)
        assert view[2][3] == "H"
        assert view[0][0] == "."

    def test_excavator_surface(self):
        grid = Grid(10, 5)
        view = grid.excavator_surface()
        assert all(view[y][x] == "." for y in range(5) for x in range(10))

    def test_max_depth_empty(self):
        grid = Grid(10, 5)
        assert grid.max_depth() == 0

    def test_max_depth_with_buildings(self):
        grid = Grid(10, 5)
        b = Building(BuildingType.HOUSE, 0)
        grid.place_building(3, 2, b)
        assert grid.max_depth() == 1

    def test_serialization_roundtrip(self):
        grid = Grid(10, 5)
        b = Building(BuildingType.TEMPLE, 0)
        grid.place_building(5, 2, b)
        grid.seal_era(0)
        b2 = Building(BuildingType.HOUSE, 1)
        grid.place_building(5, 2, b2)

        data = grid.to_dict()
        restored = Grid.from_dict(data)

        assert restored.width == grid.width
        assert restored.height == grid.height
        cell = restored.get_cell(5, 2)
        assert cell.depth == 2
        assert cell.layers[0].residue == "*"
        assert cell.layers[1].building.building_type == BuildingType.HOUSE
