"""Tests for interpreter module — scoring components."""

import pytest
import random

from tell.grid import Grid
from tell.buildings import Building, BuildingType, Culture, ERA_NAMES
from tell.excavator import Excavator, ExcavatorState
from tell.journal import FieldJournal, FeatureFlag, JournalEntry
from tell.interpreter import (
    score_chronological_accuracy,
    score_feature_identification,
    score_narrative_quality,
    score_excavation_care,
    compute_final_score,
)


def _make_game_with_data():
    """Create a grid with buildings and an excavator that has dug and flagged."""
    grid = Grid(10, 5)

    # Era 0: temple at (3,2), house at (4,2)
    b1 = Building(BuildingType.TEMPLE, 0, Culture.RELIGIOUS)
    b2 = Building(BuildingType.HOUSE, 0, Culture.RELIGIOUS)
    grid.place_building(3, 2, b1)
    grid.place_building(4, 2, b2)
    grid.seal_era(0)

    # Era 1: burial at (3,2), granary at (5,2)
    b3 = Building(BuildingType.BURIAL, 1, Culture.RELIGIOUS)
    b4 = Building(BuildingType.GRANARY, 1, Culture.AGRARIAN)
    grid.place_building(3, 2, b3)
    grid.place_building(5, 2, b4)
    grid.seal_era(1)

    return grid


class TestChronologicalAccuracy:
    def test_no_flags_gives_zero(self):
        grid = Grid(10, 5)
        journal = FieldJournal()
        score = score_chronological_accuracy(grid, journal)
        assert score == 0

    def test_with_correct_era_flags(self):
        grid = _make_game_with_data()
        journal = FieldJournal()
        # Flag with correct era names
        journal.add_flag(FeatureFlag(3, 2, 0, "neolithic temple", 0.9))
        journal.add_flag(FeatureFlag(3, 2, 1, "chalcolithic burial", 0.8))
        score = score_chronological_accuracy(grid, journal)
        assert score > 0

    def test_score_is_bounded(self):
        grid = _make_game_with_data()
        journal = FieldJournal()
        journal.add_flag(FeatureFlag(3, 2, 0, "test", 0.5))
        score = score_chronological_accuracy(grid, journal)
        assert 0 <= score <= 30


class TestFeatureIdentification:
    def test_no_flags_gives_zero(self):
        grid = Grid(10, 5)
        journal = FieldJournal()
        score = score_feature_identification(grid, journal)
        assert score == 0

    def test_correct_identification_scores_high(self):
        grid = _make_game_with_data()
        journal = FieldJournal()
        # Flag with correct building type names
        journal.add_flag(FeatureFlag(3, 2, 0, "temple", 0.9))
        journal.add_flag(FeatureFlag(4, 2, 0, "house", 0.8))
        score = score_feature_identification(grid, journal)
        assert score > 0

    def test_wrong_identification_scores_low(self):
        grid = _make_game_with_data()
        journal = FieldJournal()
        # Flag with wrong building type
        journal.add_flag(FeatureFlag(3, 2, 0, "kiln", 0.9))
        score = score_feature_identification(grid, journal)
        # Should be 0 since "kiln" doesn't match temple
        assert score < 20

    def test_score_is_bounded(self):
        grid = _make_game_with_data()
        journal = FieldJournal()
        journal.add_flag(FeatureFlag(3, 2, 0, "temple", 0.5))
        score = score_feature_identification(grid, journal)
        assert 0 <= score <= 30


class TestNarrativeQuality:
    def test_empty_journal_gives_zero(self):
        journal = FieldJournal()
        score = score_narrative_quality(journal)
        assert score == 0

    def test_entries_contribute(self):
        journal = FieldJournal()
        for i in range(15):
            journal.add_entry(JournalEntry(i, 0, 0, 0, f"Entry {i}"))
        score = score_narrative_quality(journal)
        assert score > 0

    def test_narrative_contributes(self):
        journal = FieldJournal()
        journal.narrative = (
            "This site shows evidence of a long occupation spanning multiple eras. "
            "The earliest stratum reveals religious activity, while later layers show "
            "domestic and burial practices. The chronological sequence suggests a "
            "gradual cultural shift from a religious to a militaristic society."
        )
        score = score_narrative_quality(journal)
        assert score > 0

    def test_flags_contribute(self):
        journal = FieldJournal()
        for i in range(15):
            journal.add_flag(FeatureFlag(i, 0, 0, "temple", 0.8))
        score = score_narrative_quality(journal)
        assert score > 0

    def test_score_is_bounded(self):
        journal = FieldJournal()
        journal.narrative = "A" * 300
        for i in range(20):
            journal.add_entry(JournalEntry(i, 0, 0, 0, "test"))
            journal.add_flag(FeatureFlag(i, 0, 0, "temple", 0.5))
        score = score_narrative_quality(journal)
        assert 0 <= score <= 20


class TestExcavationCare:
    def test_no_excavation_gives_neutral(self):
        grid = Grid(10, 5)
        state = ExcavatorState()
        score = score_excavation_care(grid, state)
        assert score == 10  # Neutral score for no excavation

    def test_careful_excavation_scores_high(self):
        grid = _make_game_with_data()
        # Mark layers as excavated but not disturbed
        for row in grid.cells:
            for cell in row:
                for layer in cell.layers:
                    layer.excavated = True
        state = ExcavatorState()
        score = score_excavation_care(grid, state)
        assert score > 15  # Should be near max

    def test_disturbed_excavation_scores_lower(self):
        grid = _make_game_with_data()
        # Mark all layers as excavated AND disturbed
        for row in grid.cells:
            for cell in row:
                for layer in cell.layers:
                    layer.excavated = True
                    layer.disturbed = True
        state = ExcavatorState()
        score = score_excavation_care(grid, state)
        assert score < 10

    def test_score_is_bounded(self):
        grid = Grid(10, 5)
        state = ExcavatorState()
        score = score_excavation_care(grid, state)
        assert 0 <= score <= 20


class TestComputeFinalScore:
    def test_computes_all_components(self):
        grid = _make_game_with_data()
        journal = FieldJournal()
        journal.add_flag(FeatureFlag(3, 2, 0, "temple", 0.9))
        journal.narrative = "A religious site spanning the neolithic period."
        state = ExcavatorState()

        score = compute_final_score(grid, journal, state)
        assert score.total == (
            score.chronological_accuracy
            + score.feature_identification
            + score.narrative_quality
            + score.excavation_care
        )
        assert 0 <= score.total <= 100

    def test_score_breakdown_to_dict(self):
        grid = _make_game_with_data()
        journal = FieldJournal()
        state = ExcavatorState()
        score = compute_final_score(grid, journal, state)
        d = score.to_dict()
        assert "chronological_accuracy" in d
        assert "total" in d
