"""Tests for buildings module — types, symbols, residues, costs."""

import pytest
from tell.buildings import (
    Building, BuildingType, Culture,
    BUILDING_SYMBOLS, RESIDUE_SYMBOLS, RESIDUE_NAMES,
    BUILDING_ARTIFACTS, BUILD_COST, ERA_NAMES,
    CULTURE_ARTIFACTS, COLLAPSE_REASONS,
    symbol_to_building_type, residue_to_building_type,
)


class TestBuildingType:
    def test_all_types_exist(self):
        types = [BuildingType.TEMPLE, BuildingType.HOUSE, BuildingType.GRANARY,
                 BuildingType.KILN, BuildingType.WALL, BuildingType.BURIAL,
                 BuildingType.WELL, BuildingType.MARKET]
        assert len(types) == 8

    def test_building_symbols_unique(self):
        symbols = list(BUILDING_SYMBOLS.values())
        assert len(symbols) == len(set(symbols))

    def test_residue_symbols_unique(self):
        symbols = list(RESIDUE_SYMBOLS.values())
        assert len(symbols) == len(set(symbols))


class TestBuilding:
    def test_symbol(self):
        b = Building(BuildingType.TEMPLE, 0)
        assert b.symbol == "T"

    def test_residue_symbol(self):
        b = Building(BuildingType.TEMPLE, 0)
        assert b.residue_symbol == "*"

    def test_residue_name(self):
        b = Building(BuildingType.TEMPLE, 0)
        assert b.residue_name == "ash/offerings"

    def test_artifacts(self):
        b = Building(BuildingType.TEMPLE, 0)
        artifacts = b.artifacts
        assert len(artifacts) > 0
        assert "figurines" in artifacts

    def test_artifacts_with_culture(self):
        b = Building(BuildingType.TEMPLE, 0, Culture.MILITARISTIC)
        artifacts = b.artifacts
        # Should include both temple and militaristic artifacts
        assert len(artifacts) >= 2

    def test_cost(self):
        b = Building(BuildingType.TEMPLE, 0)
        cost = b.cost
        assert "population" in cost
        assert "materials" in cost
        assert "wealth" in cost


class TestSymbolConversion:
    def test_symbol_to_building_type(self):
        assert symbol_to_building_type("T") == BuildingType.TEMPLE
        assert symbol_to_building_type("H") == BuildingType.HOUSE
        assert symbol_to_building_type("X") is None

    def test_residue_to_building_type(self):
        assert residue_to_building_type("*") == BuildingType.TEMPLE
        assert residue_to_building_type("%") == BuildingType.KILN
        assert residue_to_building_type("Z") is None


class TestConstants:
    def test_era_names(self):
        assert len(ERA_NAMES) == 5
        assert ERA_NAMES[0] == "Neolithic"

    def test_all_buildings_have_symbols(self):
        for bt in BuildingType:
            assert bt in BUILDING_SYMBOLS

    def test_all_buildings_have_residues(self):
        for bt in BuildingType:
            assert bt in RESIDUE_SYMBOLS

    def test_all_buildings_have_artifacts(self):
        for bt in BuildingType:
            assert bt in BUILDING_ARTIFACTS
            assert len(BUILDING_ARTIFACTS[bt]) > 0

    def test_all_buildings_have_costs(self):
        for bt in BuildingType:
            assert bt in BUILD_COST

    def test_collapse_reasons(self):
        assert len(COLLAPSE_REASONS) > 0

    def test_cultures(self):
        cultures = list(Culture)
        assert len(cultures) == 4
