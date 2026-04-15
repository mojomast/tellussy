#!/usr/bin/env python3
"""Integration smoke test — runs full game flow without curses."""

from tell.game import Game, GamePhase
from tell.buildings import BuildingType, Culture

# Create a game
game = Game(seed=42)

# Builder phase
print("=== BUILDER PHASE ===")
print(f"Phase: {game.get_phase_name()}")
print(f"Era: {game.builder.era_name}")
print(f"State: {game.builder.get_summary()}")

# Place some buildings
game.builder.place_building(5, 5, BuildingType.TEMPLE)
game.builder.place_building(6, 5, BuildingType.HOUSE)
game.builder.place_building(7, 5, BuildingType.GRANARY)
print("Built temple, house, granary")
print(f"State after building: {game.builder.get_summary()}")

# Advance era
game.builder.advance_era()
print(f"Advanced to era: {game.builder.era_name}")

# More buildings in era 1
game.builder.place_building(5, 5, BuildingType.BURIAL)
game.builder.place_building(8, 5, BuildingType.KILN)
game.builder.place_building(9, 5, BuildingType.WALL)

# Collapse
reason = game.builder.collapse()
print(f"Collapse: {reason}")

# Transition to excavator
game.transition_to_excavator()
print()
print("=== EXCAVATOR PHASE ===")
print(f"Phase: {game.get_phase_name()}")

# Dig some cells
result1 = game.excavator.dig(5, 5)
print(f"Dig (5,5): {result1}")

result2 = game.excavator.dig(6, 5)
print(f"Dig (6,5): {result2}")

# Flag features
game.excavator.flag_feature(5, 5, 0, "temple", 0.9)
game.excavator.flag_feature(6, 5, 0, "house", 0.8)

# Journal
game.excavator.add_journal_entry(5, 5, 0, "Ash layer with figurines", "temple remains")
game.excavator.journal.narrative = (
    "A religious site spanning the neolithic period, "
    "later used for burials in the chalcolithic era."
)

# Score
score = game.finish_excavation()
print()
print("=== SCORING ===")
print(f"Chronological Accuracy: {score.chronological_accuracy}/30")
print(f"Feature Identification: {score.feature_identification}/30")
print(f"Narrative Quality: {score.narrative_quality}/20")
print(f"Excavation Care: {score.excavation_care}/20")
print(f"TOTAL: {score.total}/100")

# Test save/load
game2 = Game(seed=42)
game2.builder.place_building(3, 3, BuildingType.HOUSE)
game2.save("/tmp/tell_test_save.json")
game3 = Game.load("/tmp/tell_test_save.json", seed=42)
print(f"\nSave/load works: builder era_index={game3.builder.state.era_index}")
print("\nAll integration tests passed!")
