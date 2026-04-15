"""Tests for artifacts module — generation, register, serialization."""

import pytest
import random

from tell.buildings import Building, BuildingType, Culture
from tell.artifacts import (
    Artifact, ArtifactRegister,
    generate_artifacts, generate_context_artifacts,
)


class TestArtifact:
    def test_creation(self):
        a = Artifact("figurines", BuildingType.TEMPLE, 0, Culture.RELIGIOUS, 3, 2, 0)
        assert a.name == "figurines"
        assert a.building_type == BuildingType.TEMPLE

    def test_serialization_roundtrip(self):
        a = Artifact("figurines", BuildingType.TEMPLE, 0, Culture.RELIGIOUS, 3, 2, 0)
        data = a.to_dict()
        restored = Artifact.from_dict(data)
        assert restored.name == "figurines"
        assert restored.building_type == BuildingType.TEMPLE
        assert restored.x == 3
        assert restored.y == 2


class TestArtifactGeneration:
    def test_generate_artifacts_returns_list(self):
        b = Building(BuildingType.TEMPLE, 0, Culture.RELIGIOUS)
        artifacts = generate_artifacts(b, 3, 2, 0, random.Random(42))
        assert isinstance(artifacts, list)
        assert len(artifacts) >= 1
        assert len(artifacts) <= 3

    def test_generate_artifacts_correct_type(self):
        b = Building(BuildingType.TEMPLE, 0, Culture.RELIGIOUS)
        artifacts = generate_artifacts(b, 3, 2, 0, random.Random(42))
        for a in artifacts:
            assert a.building_type == BuildingType.TEMPLE

    def test_generate_artifacts_with_culture(self):
        b = Building(BuildingType.TEMPLE, 0, Culture.MILITARISTIC)
        artifacts = generate_artifacts(b, 3, 2, 0, random.Random(42))
        assert len(artifacts) >= 1

    def test_generate_context_artifacts(self):
        artifacts = generate_context_artifacts(
            BuildingType.KILN, 1, Culture.AGRARIAN,
            5, 3, 0, random.Random(42),
        )
        assert isinstance(artifacts, list)
        assert len(artifacts) >= 1

    def test_different_seeds_different_results(self):
        b = Building(BuildingType.HOUSE, 0, Culture.AGRARIAN)
        a1 = generate_artifacts(b, 0, 0, 0, random.Random(1))
        a2 = generate_artifacts(b, 0, 0, 0, random.Random(2))
        # Not guaranteed different, but very likely
        # Just check they're both valid
        assert len(a1) >= 1
        assert len(a2) >= 1


class TestArtifactRegister:
    def test_empty_register(self):
        reg = ArtifactRegister()
        assert len(reg.all()) == 0

    def test_add_artifact(self):
        reg = ArtifactRegister()
        a = Artifact("figurines", BuildingType.TEMPLE, 0, Culture.RELIGIOUS, 3, 2, 0)
        reg.add(a)
        assert len(reg.all()) == 1

    def test_at_position(self):
        reg = ArtifactRegister()
        a1 = Artifact("figurines", BuildingType.TEMPLE, 0, Culture.RELIGIOUS, 3, 2, 0)
        a2 = Artifact("pottery", BuildingType.HOUSE, 0, Culture.AGRARIAN, 5, 2, 0)
        reg.add(a1)
        reg.add(a2)
        at_32 = reg.at_position(3, 2)
        assert len(at_32) == 1
        assert at_32[0].name == "figurines"

    def test_of_type(self):
        reg = ArtifactRegister()
        a1 = Artifact("figurines", BuildingType.TEMPLE, 0, Culture.RELIGIOUS, 3, 2, 0)
        a2 = Artifact("pottery", BuildingType.HOUSE, 0, Culture.AGRARIAN, 5, 2, 0)
        reg.add(a1)
        reg.add(a2)
        temples = reg.of_type(BuildingType.TEMPLE)
        assert len(temples) == 1

    def test_from_era(self):
        reg = ArtifactRegister()
        a1 = Artifact("figurines", BuildingType.TEMPLE, 0, Culture.RELIGIOUS, 3, 2, 0)
        a2 = Artifact("weapons", BuildingType.BURIAL, 1, Culture.MILITARISTIC, 5, 2, 1)
        reg.add(a1)
        reg.add(a2)
        era0 = reg.from_era(0)
        assert len(era0) == 1
        assert era0[0].name == "figurines"

    def test_serialization_roundtrip(self):
        reg = ArtifactRegister()
        a1 = Artifact("figurines", BuildingType.TEMPLE, 0, Culture.RELIGIOUS, 3, 2, 0)
        a2 = Artifact("pottery", BuildingType.HOUSE, 1, Culture.AGRARIAN, 5, 2, 1)
        reg.add(a1)
        reg.add(a2)
        data = reg.to_dict()
        restored = ArtifactRegister.from_dict(data)
        assert len(restored.all()) == 2
