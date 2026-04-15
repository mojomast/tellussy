"""Field journal management for the excavation phase."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class JournalEntry:
    """A single entry in the field journal."""
    turn: int
    x: int
    y: int
    depth: int
    text: str
    interpretation: Optional[str] = None  # What the player thinks this is
    timestamp: str = ""

    def __post_init__(self) -> None:
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict:
        return {
            "turn": self.turn,
            "x": self.x,
            "y": self.y,
            "depth": self.depth,
            "text": self.text,
            "interpretation": self.interpretation,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: dict) -> JournalEntry:
        return cls(
            turn=data["turn"],
            x=data["x"],
            y=data["y"],
            depth=data["depth"],
            text=data["text"],
            interpretation=data.get("interpretation"),
            timestamp=data.get("timestamp", ""),
        )


@dataclass
class FeatureFlag:
    """A flagged feature — the player's interpretation of a cell/layer."""
    x: int
    y: int
    depth: int
    interpretation: str  # e.g., "temple", "house", "burial"
    confidence: float = 0.5  # 0.0 to 1.0

    def to_dict(self) -> dict:
        return {
            "x": self.x,
            "y": self.y,
            "depth": self.depth,
            "interpretation": self.interpretation,
            "confidence": self.confidence,
        }

    @classmethod
    def from_dict(cls, data: dict) -> FeatureFlag:
        return cls(
            x=data["x"],
            y=data["y"],
            depth=data["depth"],
            interpretation=data["interpretation"],
            confidence=data.get("confidence", 0.5),
        )


@dataclass
class FieldJournal:
    """The excavator's field journal — stores entries and feature flags."""
    entries: list[JournalEntry] = field(default_factory=list)
    flags: list[FeatureFlag] = field(default_factory=list)
    narrative: str = ""  # The player's overall narrative interpretation

    def add_entry(self, entry: JournalEntry) -> None:
        self.entries.append(entry)

    def add_flag(self, flag: FeatureFlag) -> None:
        # Remove existing flag at same position/depth
        self.flags = [
            f for f in self.flags
            if not (f.x == flag.x and f.y == flag.y and f.depth == flag.depth)
        ]
        self.flags.append(flag)

    def get_flags_at(self, x: int, y: int) -> list[FeatureFlag]:
        return [f for f in self.flags if f.x == x and f.y == y]

    def get_entries_at(self, x: int, y: int) -> list[JournalEntry]:
        return [e for e in self.entries if e.x == x and e.y == y]

    def get_flag_at_depth(self, x: int, y: int, depth: int) -> Optional[FeatureFlag]:
        for f in self.flags:
            if f.x == x and f.y == y and f.depth == depth:
                return f
        return None

    def to_dict(self) -> dict:
        return {
            "entries": [e.to_dict() for e in self.entries],
            "flags": [f.to_dict() for f in self.flags],
            "narrative": self.narrative,
        }

    @classmethod
    def from_dict(cls, data: dict) -> FieldJournal:
        journal = cls()
        for ed in data.get("entries", []):
            journal.add_entry(JournalEntry.from_dict(ed))
        for fd in data.get("flags", []):
            journal.add_flag(FeatureFlag.from_dict(fd))
        journal.narrative = data.get("narrative", "")
        return journal
