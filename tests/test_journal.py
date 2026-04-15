"""Tests for journal module — entries, flags, serialization."""

import pytest

from tell.journal import JournalEntry, FeatureFlag, FieldJournal


class TestJournalEntry:
    def test_creation(self):
        entry = JournalEntry(turn=1, x=3, y=2, depth=0, text="Found ash layer")
        assert entry.turn == 1
        assert entry.text == "Found ash layer"
        assert entry.interpretation is None

    def test_with_interpretation(self):
        entry = JournalEntry(
            turn=1, x=3, y=2, depth=0,
            text="Found ash layer", interpretation="temple remains"
        )
        assert entry.interpretation == "temple remains"

    def test_auto_timestamp(self):
        entry = JournalEntry(turn=1, x=3, y=2, depth=0, text="Test")
        assert entry.timestamp != ""

    def test_serialization_roundtrip(self):
        entry = JournalEntry(
            turn=1, x=3, y=2, depth=0,
            text="Found ash", interpretation="temple"
        )
        data = entry.to_dict()
        restored = JournalEntry.from_dict(data)
        assert restored.turn == 1
        assert restored.text == "Found ash"
        assert restored.interpretation == "temple"


class TestFeatureFlag:
    def test_creation(self):
        flag = FeatureFlag(x=3, y=2, depth=0, interpretation="temple")
        assert flag.x == 3
        assert flag.confidence == 0.5  # default

    def test_with_confidence(self):
        flag = FeatureFlag(x=3, y=2, depth=0, interpretation="temple", confidence=0.9)
        assert flag.confidence == 0.9

    def test_serialization_roundtrip(self):
        flag = FeatureFlag(x=3, y=2, depth=0, interpretation="temple", confidence=0.8)
        data = flag.to_dict()
        restored = FeatureFlag.from_dict(data)
        assert restored.x == 3
        assert restored.interpretation == "temple"
        assert restored.confidence == 0.8


class TestFieldJournal:
    def test_empty_journal(self):
        journal = FieldJournal()
        assert len(journal.entries) == 0
        assert len(journal.flags) == 0
        assert journal.narrative == ""

    def test_add_entry(self):
        journal = FieldJournal()
        entry = JournalEntry(turn=1, x=3, y=2, depth=0, text="Test")
        journal.add_entry(entry)
        assert len(journal.entries) == 1

    def test_add_flag(self):
        journal = FieldJournal()
        flag = FeatureFlag(x=3, y=2, depth=0, interpretation="temple")
        journal.add_flag(flag)
        assert len(journal.flags) == 1

    def test_add_flag_overwrites_same_position(self):
        journal = FieldJournal()
        f1 = FeatureFlag(x=3, y=2, depth=0, interpretation="temple")
        f2 = FeatureFlag(x=3, y=2, depth=0, interpretation="house")
        journal.add_flag(f1)
        journal.add_flag(f2)
        assert len(journal.flags) == 1
        assert journal.flags[0].interpretation == "house"

    def test_add_flag_different_depths(self):
        journal = FieldJournal()
        f1 = FeatureFlag(x=3, y=2, depth=0, interpretation="temple")
        f2 = FeatureFlag(x=3, y=2, depth=1, interpretation="burial")
        journal.add_flag(f1)
        journal.add_flag(f2)
        assert len(journal.flags) == 2

    def test_get_flags_at(self):
        journal = FieldJournal()
        f1 = FeatureFlag(x=3, y=2, depth=0, interpretation="temple")
        f2 = FeatureFlag(x=5, y=2, depth=0, interpretation="house")
        journal.add_flag(f1)
        journal.add_flag(f2)
        at_32 = journal.get_flags_at(3, 2)
        assert len(at_32) == 1

    def test_get_entries_at(self):
        journal = FieldJournal()
        e1 = JournalEntry(turn=1, x=3, y=2, depth=0, text="Test1")
        e2 = JournalEntry(turn=2, x=5, y=2, depth=0, text="Test2")
        journal.add_entry(e1)
        journal.add_entry(e2)
        at_32 = journal.get_entries_at(3, 2)
        assert len(at_32) == 1

    def test_get_flag_at_depth(self):
        journal = FieldJournal()
        f1 = FeatureFlag(x=3, y=2, depth=0, interpretation="temple")
        f2 = FeatureFlag(x=3, y=2, depth=1, interpretation="burial")
        journal.add_flag(f1)
        journal.add_flag(f2)
        found = journal.get_flag_at_depth(3, 2, 0)
        assert found is not None
        assert found.interpretation == "temple"

    def test_serialization_roundtrip(self):
        journal = FieldJournal()
        journal.add_entry(JournalEntry(turn=1, x=3, y=2, depth=0, text="Test"))
        journal.add_flag(FeatureFlag(x=3, y=2, depth=0, interpretation="temple"))
        journal.narrative = "A story of ancient peoples."
        data = journal.to_dict()
        restored = FieldJournal.from_dict(data)
        assert len(restored.entries) == 1
        assert len(restored.flags) == 1
        assert restored.narrative == "A story of ancient peoples."
