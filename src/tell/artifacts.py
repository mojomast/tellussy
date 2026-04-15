"""Artifact generation from building residues and cultural context."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Optional

from tell.buildings import Building, BuildingType, BUILDING_ARTIFACTS, CULTURE_ARTIFACTS, Culture


@dataclass
class Artifact:
    """An artifact discovered during excavation."""
    name: str
    building_type: BuildingType
    era_index: int
    culture: Culture
    x: int
    y: int
    depth: int  # which layer (0 = bottom/oldest)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "building_type": self.building_type.value,
            "era_index": self.era_index,
            "culture": self.culture.value,
            "x": self.x,
            "y": self.y,
            "depth": self.depth,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Artifact:
        return cls(
            name=data["name"],
            building_type=BuildingType(data["building_type"]),
            era_index=data["era_index"],
            culture=Culture(data["culture"]),
            x=data["x"],
            y=data["y"],
            depth=data["depth"],
        )


def generate_artifacts(
    building: Building,
    x: int,
    y: int,
    depth: int,
    rng: random.Random | None = None,
) -> list[Artifact]:
    """Generate artifacts for a building at a given location.

    Returns 1-3 artifacts based on building type and culture.
    """
    if rng is None:
        rng = random.Random()

    base_artifacts = list(BUILDING_ARTIFACTS[building.building_type])
    culture_artifacts = list(CULTURE_ARTIFACTS.get(building.culture, []))

    # Merge and pick
    all_possible = base_artifacts + culture_artifacts
    count = rng.randint(1, min(3, len(all_possible)))
    chosen = rng.sample(all_possible, count)

    return [
        Artifact(
            name=name,
            building_type=building.building_type,
            era_index=building.era_index,
            culture=building.culture,
            x=x,
            y=y,
            depth=depth,
        )
        for name in chosen
    ]


def generate_context_artifacts(
    building_type: BuildingType,
    era_index: int,
    culture: Culture,
    x: int,
    y: int,
    depth: int,
    rng: random.Random | None = None,
) -> list[Artifact]:
    """Generate artifacts from residue (no building object available).

    Used during excavation when we find residues.
    """
    if rng is None:
        rng = random.Random()

    base = list(BUILDING_ARTIFACTS[building_type])
    culture_items = list(CULTURE_ARTIFACTS.get(culture, []))
    all_possible = base + culture_items

    count = rng.randint(1, min(2, len(all_possible)))
    chosen = rng.sample(all_possible, count)

    return [
        Artifact(
            name=name,
            building_type=building_type,
            era_index=era_index,
            culture=culture,
            x=x,
            y=y,
            depth=depth,
        )
        for name in chosen
    ]


@dataclass
class ArtifactRegister:
    """Tracks all discovered artifacts during excavation."""
    artifacts: list[Artifact] = field(default_factory=list)

    def add(self, artifact: Artifact) -> None:
        self.artifacts.append(artifact)

    def at_position(self, x: int, y: int) -> list[Artifact]:
        return [a for a in self.artifacts if a.x == x and a.y == y]

    def at_depth(self, depth: int) -> list[Artifact]:
        return [a for a in self.artifacts if a.depth == depth]

    def of_type(self, building_type: BuildingType) -> list[Artifact]:
        return [a for a in self.artifacts if a.building_type == building_type]

    def from_era(self, era_index: int) -> list[Artifact]:
        return [a for a in self.artifacts if a.era_index == era_index]

    def all(self) -> list[Artifact]:
        return list(self.artifacts)

    def to_dict(self) -> dict:
        return {"artifacts": [a.to_dict() for a in self.artifacts]}

    @classmethod
    def from_dict(cls, data: dict) -> ArtifactRegister:
        reg = cls()
        for ad in data.get("artifacts", []):
            reg.add(Artifact.from_dict(ad))
        return reg
