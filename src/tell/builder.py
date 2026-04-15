"""Phase 1: Builder mechanics.

Place buildings, manage resources, advance eras, handle events.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Optional

from tell.buildings import (
    Building,
    BuildingType,
    BUILD_COST,
    ERA_NAMES,
    COLLAPSE_REASONS,
    Culture,
)
from tell.grid import Grid
from tell.events import GameEvent, roll_event


@dataclass
class BuilderState:
    """State of the builder phase."""
    era_index: int = 0
    turn: int = 0
    max_turns: int = 150
    population: int = 10
    food: int = 20
    materials: int = 15
    wealth: int = 5
    morale: int = 5
    culture: Culture = Culture.AGRARIAN
    buildings_placed: int = 0
    events: list[GameEvent] = field(default_factory=list)
    collapse_reason: str = ""
    finished: bool = False

    def to_dict(self) -> dict:
        return {
            "era_index": self.era_index,
            "turn": self.turn,
            "max_turns": self.max_turns,
            "population": self.population,
            "food": self.food,
            "materials": self.materials,
            "wealth": self.wealth,
            "morale": self.morale,
            "culture": self.culture.value,
            "buildings_placed": self.buildings_placed,
            "events": [e.to_dict() for e in self.events],
            "collapse_reason": self.collapse_reason,
            "finished": self.finished,
        }

    @classmethod
    def from_dict(cls, data: dict) -> BuilderState:
        return cls(
            era_index=data["era_index"],
            turn=data["turn"],
            max_turns=data.get("max_turns", 150),
            population=data["population"],
            food=data["food"],
            materials=data["materials"],
            wealth=data["wealth"],
            morale=data.get("morale", 5),
            culture=Culture(data.get("culture", "agrarian")),
            buildings_placed=data.get("buildings_placed", 0),
            events=[GameEvent.from_dict(e) for e in data.get("events", [])],
            collapse_reason=data.get("collapse_reason", ""),
            finished=data.get("finished", False),
        )


class Builder:
    """Manages the building phase of the game."""

    def __init__(
        self,
        grid: Grid,
        state: BuilderState | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self.grid = grid
        self.state = state or BuilderState()
        self.rng = rng or random.Random()

    @property
    def era_name(self) -> str:
        idx = self.state.era_index
        if idx < len(ERA_NAMES):
            return ERA_NAMES[idx]
        return f"Era {idx}"

    @property
    def is_finished(self) -> bool:
        return self.state.finished or self.state.turn >= self.state.max_turns

    def can_build(self, building_type: BuildingType) -> bool:
        """Check if we can afford to build the given type."""
        cost = BUILD_COST[building_type]
        if self.state.population < cost.get("population", 0):
            return False
        if self.state.materials < cost.get("materials", 0):
            return False
        if self.state.wealth < cost.get("wealth", 0):
            return False
        return True

    def place_building(self, x: int, y: int, building_type: BuildingType) -> bool:
        """Place a building at the given location."""
        if not self.grid.in_bounds(x, y):
            return False
        if not self.can_build(building_type):
            return False

        building = Building(
            building_type=building_type,
            era_index=self.state.era_index,
            culture=self.state.culture,
        )

        if not self.grid.place_building(x, y, building):
            return False

        # Deduct cost
        cost = BUILD_COST[building_type]
        self.state.population -= cost.get("population", 0)
        self.state.materials -= cost.get("materials", 0)
        self.state.wealth -= cost.get("wealth", 0)
        self.state.buildings_placed += 1

        # Population grows with houses
        if building_type == BuildingType.HOUSE:
            self.state.population += 2

        return True

    def demolish(self, x: int, y: int) -> bool:
        """Demolish a building at the current era layer. Refunds half cost."""
        if not self.grid.in_bounds(x, y):
            return False

        cell = self.grid.get_cell(x, y)
        layer = cell.current_era_layer(self.state.era_index)
        if layer is None or layer.building is None:
            return False

        building = layer.building
        cost = BUILD_COST[building.building_type]

        # Refund half
        self.state.materials += cost.get("materials", 0) // 2
        self.state.wealth += cost.get("wealth", 0) // 2

        layer.building = None
        return True

    def advance_era(self) -> bool:
        """Advance to the next era. Seals current layer."""
        if self.state.era_index >= len(ERA_NAMES) - 1:
            # Last era — civilization falls
            self.collapse()
            return False

        # Seal current era
        self.grid.seal_era(self.state.era_index)
        self.state.era_index += 1

        # Era transition resource bonus
        self.state.food += 5
        self.state.materials += 3
        self.state.morale += 1

        return True

    def collapse(self) -> str:
        """Civilization collapses. End of builder phase."""
        # Seal all remaining layers
        self.grid.seal_era(self.state.era_index)

        reason = self.rng.choice(COLLAPSE_REASONS)
        self.state.collapse_reason = reason
        self.state.finished = True
        return reason

    def process_turn(self) -> Optional[GameEvent]:
        """Process one turn: resource generation, events."""
        self.state.turn += 1

        # Resource generation per turn
        self.state.food += 1
        self.state.materials += 1

        # Population consumes food
        food_needed = self.state.population // 3
        self.state.food -= food_needed
        if self.state.food < 0:
            self.state.food = 0
            self.state.population = max(1, self.state.population - 1)

        # Population cap from morale
        if self.state.morale > 5:
            self.state.population += 1

        # Roll for events
        event = roll_event(self.state.era_index, self.state.turn, self.rng)
        if event is not None:
            self.state.events.append(event)
            self._apply_event(event)
            return event
        return None

    def _apply_event(self, event: GameEvent) -> None:
        """Apply event effects to resources."""
        self.state.food = max(0, self.state.food + event.effects.get("food", 0))
        self.state.materials = max(0, self.state.materials + event.effects.get("materials", 0))
        self.state.wealth = max(0, self.state.wealth + event.effects.get("wealth", 0))
        self.state.population = max(1, self.state.population + event.effects.get("population", 0))
        self.state.morale = max(0, self.state.morale + event.effects.get("morale", 0))

    def get_summary(self) -> dict:
        """Get a summary of the current builder state."""
        return {
            "era": self.era_name,
            "era_index": self.state.era_index,
            "turn": self.state.turn,
            "population": self.state.population,
            "food": self.state.food,
            "materials": self.state.materials,
            "wealth": self.state.wealth,
            "morale": self.state.morale,
            "buildings_placed": self.state.buildings_placed,
        }
