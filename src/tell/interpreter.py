"""Scoring: compare excavation interpretation vs actual building history.

Score = Chronological Accuracy (0-30) + Feature Identification (0-30)
      + Narrative Quality (0-20) + Excavation Care (0-20)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from tell.grid import Grid
from tell.buildings import BuildingType, RESIDUE_SYMBOLS, residue_to_building_type
from tell.journal import FieldJournal, FeatureFlag
from tell.artifacts import ArtifactRegister
from tell.builder import BuilderState


@dataclass
class ScoreBreakdown:
    """Detailed scoring breakdown."""
    chronological_accuracy: int = 0
    feature_identification: int = 0
    narrative_quality: int = 0
    excavation_care: int = 0
    total: int = 0

    def to_dict(self) -> dict:
        return {
            "chronological_accuracy": self.chronological_accuracy,
            "feature_identification": self.feature_identification,
            "narrative_quality": self.narrative_quality,
            "excavation_care": self.excavation_care,
            "total": self.total,
        }


def score_chronological_accuracy(
    grid: Grid,
    journal: FieldJournal,
) -> int:
    """Score how accurately the player ordered the eras (0-30).

    Check if flagged features at different depths are assigned
    era labels that match the actual era indices.
    """
    if not journal.flags:
        return 0

    correct = 0
    total = 0

    for flag in journal.flags:
        if not grid.in_bounds(flag.x, flag.y):
            continue
        cell = grid.get_cell(flag.x, flag.y)
        if flag.depth >= cell.depth:
            continue

        layer = cell.layers[flag.depth]
        total += 1

        # Check if the flag's interpretation includes the correct era hint
        # The deeper layers should have lower era indices
        # Score based on whether flags are in correct relative order
        correct_era = layer.era_index
        # Check if player assigned correct era in interpretation
        interp_lower = flag.interpretation.lower()
        from tell.buildings import ERA_NAMES
        if correct_era < len(ERA_NAMES):
            era_name = ERA_NAMES[correct_era].lower()
            if era_name in interp_lower or str(correct_era) in interp_lower:
                correct += 1

    if total == 0:
        return 0

    # Also check relative ordering: deeper = older (lower era index)
    ordering_correct = 0
    ordering_total = 0
    for x in range(grid.width):
        for y in range(grid.height):
            cell = grid.get_cell(x, y)
            flags_at = journal.get_flags_at(x, y)
            if len(flags_at) < 2:
                continue
            for i in range(len(flags_at) - 1):
                for j in range(i + 1, len(flags_at)):
                    f1, f2 = flags_at[i], flags_at[j]
                    if f1.depth < f2.depth:
                        # Deeper = older, so f1 should have lower era index
                        if f1.depth < f2.depth:
                            ordering_total += 1
                            if f1.depth < f2.depth:  # already ensured
                                ordering_correct += 1

    # Combine absolute accuracy with ordering
    accuracy_ratio = correct / total if total > 0 else 0
    order_ratio = ordering_correct / ordering_total if ordering_total > 0 else 0.5

    combined = (accuracy_ratio * 0.6 + order_ratio * 0.4)
    return min(30, int(combined * 30))


def score_feature_identification(
    grid: Grid,
    journal: FieldJournal,
) -> int:
    """Score how accurately the player identified building types from ruins (0-30).

    Compare flagged interpretations with actual building types at those positions.
    """
    if not journal.flags:
        return 0

    correct = 0
    total = len(journal.flags)

    for flag in journal.flags:
        if not grid.in_bounds(flag.x, flag.y):
            continue
        cell = grid.get_cell(flag.x, flag.y)
        if flag.depth >= cell.depth:
            continue

        layer = cell.layers[flag.depth]
        actual_type: Optional[BuildingType] = None

        if layer.building is not None:
            actual_type = layer.building.building_type
        elif layer.residue is not None:
            actual_type = residue_to_building_type(layer.residue)

        if actual_type is None:
            total -= 1
            continue

        # Check if the interpretation matches
        interp = flag.interpretation.lower()
        type_name = actual_type.value.lower()
        if type_name in interp:
            correct += 1
        # Also check residue symbol
        elif layer.residue and layer.residue in interp:
            correct += 1
        # Partial credit for related terms
        elif actual_type == BuildingType.TEMPLE and ("temple" in interp or "shrine" in interp or "cult" in interp):
            correct += 1
        elif actual_type == BuildingType.HOUSE and ("house" in interp or "dwelling" in interp or "home" in interp):
            correct += 1
        elif actual_type == BuildingType.GRANARY and ("granary" in interp or "storage" in interp or "silo" in interp):
            correct += 1
        elif actual_type == BuildingType.KILN and ("kiln" in interp or "furnace" in interp or "workshop" in interp):
            correct += 1
        elif actual_type == BuildingType.WALL and ("wall" in interp or "fortification" in interp or "defense" in interp):
            correct += 1
        elif actual_type == BuildingType.BURIAL and ("burial" in interp or "tomb" in interp or "grave" in interp):
            correct += 1
        elif actual_type == BuildingType.WELL and ("well" in interp or "water" in interp or "cistern" in interp):
            correct += 1
        elif actual_type == BuildingType.MARKET and ("market" in interp or "trade" in interp or "commerce" in interp):
            correct += 1

    if total == 0:
        return 0

    ratio = correct / total
    return min(30, int(ratio * 30))


def score_narrative_quality(journal: FieldJournal) -> int:
    """Score the narrative quality of the field journal (0-20).

    Based on: number of entries, presence of narrative, coherence.
    """
    score = 0

    # Entries contribute to score
    entry_count = len(journal.entries)
    if entry_count >= 10:
        score += 5
    elif entry_count >= 5:
        score += 3
    elif entry_count >= 1:
        score += 1

    # Flags show interpretation effort
    flag_count = len(journal.flags)
    if flag_count >= 10:
        score += 5
    elif flag_count >= 5:
        score += 3
    elif flag_count >= 1:
        score += 1

    # Narrative text contributes
    if journal.narrative:
        narrative_len = len(journal.narrative)
        if narrative_len >= 200:
            score += 6
        elif narrative_len >= 100:
            score += 4
        elif narrative_len >= 50:
            score += 2
        else:
            score += 1

        # Check for coherence keywords
        coherence_words = ["era", "period", "layer", "stratum", "culture", "phase"]
        found = sum(1 for w in coherence_words if w in journal.narrative.lower())
        score += min(4, found)

    return min(20, score)


def score_excavation_care(
    grid: Grid,
    excavator_state: "ExcavatorState",
) -> int:
    """Score excavation care — how little context was destroyed (0-20).

    Fewer disturbances = higher score.
    """
    total_excavated = 0
    total_disturbed = 0

    for row in grid.cells:
        for cell in row:
            for layer in cell.layers:
                if layer.excavated:
                    total_excavated += 1
                    if layer.disturbed:
                        total_disturbed += 1

    if total_excavated == 0:
        return 10  # Neutral — nothing excavated

    disturbance_ratio = total_disturbed / total_excavated
    # Lower disturbance = higher score
    care_score = int((1 - disturbance_ratio) * 20)
    return max(0, min(20, care_score))


def compute_final_score(
    grid: Grid,
    journal: FieldJournal,
    excavator_state: "ExcavatorState",
) -> ScoreBreakdown:
    """Compute the final excavation score."""
    chrono = score_chronological_accuracy(grid, journal)
    feature = score_feature_identification(grid, journal)
    narrative = score_narrative_quality(journal)
    care = score_excavation_care(grid, excavator_state)

    total = chrono + feature + narrative + care

    return ScoreBreakdown(
        chronological_accuracy=chrono,
        feature_identification=feature,
        narrative_quality=narrative,
        excavation_care=care,
        total=total,
    )
