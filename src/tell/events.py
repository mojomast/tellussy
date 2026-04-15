"""Era events — drought, raid, festival, etc.

Events add flavor and modify resources during the builder phase.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class EventType(Enum):
    DROUGHT = "drought"
    RAID = "raid"
    FESTIVAL = "festival"
    PLAGUE = "plague"
    TRADE_CARAVAN = "trade_caravan"
    EARTHQUAKE = "earthquake"
    BOUNTIFUL_HARVEST = "bountiful_harvest"
    RELIGIOUS_REVIVAL = "religious_revival"


# Event descriptions
EVENT_DESCRIPTIONS: dict[EventType, str] = {
    EventType.DROUGHT: "A severe drought withers the crops. Food stores dwindle.",
    EventType.RAID: "Raiders attack the outskirts! Structures are damaged.",
    EventType.FESTIVAL: "A grand festival celebrates the harvest. Morale soars.",
    EventType.PLAGUE: "Sickness spreads through the settlement. Population declines.",
    EventType.TRADE_CARAVAN: "A trade caravan arrives with exotic goods and materials.",
    EventType.EARTHQUAKE: "The earth shakes! Some buildings are damaged.",
    EventType.BOUNTIFUL_HARVEST: "The gods smile — a bountiful harvest fills the granaries.",
    EventType.RELIGIOUS_REVIVAL: "A religious revival sweeps the people. Temples gain prominence.",
}

# Resource effects of each event type
EVENT_EFFECTS: dict[EventType, dict[str, int]] = {
    EventType.DROUGHT: {"food": -5, "population": -1, "morale": -2},
    EventType.RAID: {"materials": -3, "wealth": -2, "population": -2, "morale": -3},
    EventType.FESTIVAL: {"food": -2, "morale": 5, "wealth": 1},
    EventType.PLAGUE: {"population": -3, "morale": -4},
    EventType.TRADE_CARAVAN: {"materials": 4, "wealth": 3, "food": 2},
    EventType.EARTHQUAKE: {"materials": -4, "population": -1, "morale": -2},
    EventType.BOUNTIFUL_HARVEST: {"food": 8, "morale": 3},
    EventType.RELIGIOUS_REVIVAL: {"morale": 4, "wealth": 1},
}


@dataclass
class GameEvent:
    """An event that occurs during gameplay."""
    event_type: EventType
    era_index: int
    turn: int
    description: str
    effects: dict[str, int]

    def to_dict(self) -> dict:
        return {
            "event_type": self.event_type.value,
            "era_index": self.era_index,
            "turn": self.turn,
            "description": self.description,
            "effects": self.effects,
        }

    @classmethod
    def from_dict(cls, data: dict) -> GameEvent:
        return cls(
            event_type=EventType(data["event_type"]),
            era_index=data["era_index"],
            turn=data["turn"],
            description=data["description"],
            effects=data["effects"],
        )


def roll_event(
    era_index: int,
    turn: int,
    rng: random.Random | None = None,
) -> Optional[GameEvent]:
    """Roll for a random event. Returns None if no event occurs.

    There's a ~30% chance of an event per roll.
    """
    if rng is None:
        rng = random.Random()

    if rng.random() > 0.30:
        return None

    event_type = rng.choice(list(EventType))
    description = EVENT_DESCRIPTIONS[event_type]
    effects = dict(EVENT_EFFECTS[event_type])

    return GameEvent(
        event_type=event_type,
        era_index=era_index,
        turn=turn,
        description=description,
        effects=effects,
    )


def get_event_description(event_type: EventType) -> str:
    """Get the description for an event type."""
    return EVENT_DESCRIPTIONS.get(event_type, "An unknown event occurs.")


def get_event_effects(event_type: EventType) -> dict[str, int]:
    """Get the resource effects for an event type."""
    return dict(EVENT_EFFECTS.get(event_type, {}))
