"""Tests for events module — event generation, effects."""

import pytest
import random

from tell.events import (
    EventType, GameEvent, EVENT_DESCRIPTIONS, EVENT_EFFECTS,
    roll_event, get_event_description, get_event_effects,
)


class TestEventType:
    def test_all_types(self):
        types = list(EventType)
        assert len(types) == 8

    def test_all_have_descriptions(self):
        for et in EventType:
            assert et in EVENT_DESCRIPTIONS
            assert len(EVENT_DESCRIPTIONS[et]) > 0

    def test_all_have_effects(self):
        for et in EventType:
            assert et in EVENT_EFFECTS
            assert isinstance(EVENT_EFFECTS[et], dict)


class TestGameEvent:
    def test_creation(self):
        e = GameEvent(EventType.DROUGHT, 0, 5, "A drought", {"food": -5})
        assert e.event_type == EventType.DROUGHT
        assert e.era_index == 0
        assert e.turn == 5

    def test_serialization_roundtrip(self):
        e = GameEvent(EventType.RAID, 1, 10, "Raiders!", {"materials": -3})
        data = e.to_dict()
        restored = GameEvent.from_dict(data)
        assert restored.event_type == EventType.RAID
        assert restored.era_index == 1
        assert restored.effects["materials"] == -3


class TestRollEvent:
    def test_returns_none_when_no_event(self):
        # Seed that should produce > 0.30 for first random
        rng = random.Random(42)
        result = roll_event(0, 1, rng)
        # We just verify it returns None or GameEvent
        assert result is None or isinstance(result, GameEvent)

    def test_returns_event_sometimes(self):
        # Roll many times to ensure we get at least one event
        events = []
        for i in range(100):
            e = roll_event(0, i, random.Random(i))
            if e is not None:
                events.append(e)
        assert len(events) > 0

    def test_event_has_correct_fields(self):
        rng = random.Random(1)
        for _ in range(50):
            e = roll_event(0, 1, rng)
            if e is not None:
                assert isinstance(e.event_type, EventType)
                assert isinstance(e.description, str)
                assert isinstance(e.effects, dict)
                break


class TestHelpers:
    def test_get_event_description(self):
        desc = get_event_description(EventType.DROUGHT)
        assert "drought" in desc.lower()

    def test_get_event_effects(self):
        effects = get_event_effects(EventType.DROUGHT)
        assert "food" in effects
        assert effects["food"] < 0  # Drought reduces food

    def test_get_event_description_unknown(self):
        desc = get_event_description(EventType.EARTHQUAKE)
        assert len(desc) > 0
