"""Validated, versioned tabular dataset imports for exploratory analysis."""

from datetime import datetime
from math import isfinite

from pydantic import BaseModel, Field, model_validator


class SampleInput(BaseModel):
    sample_id: str = Field(min_length=1, max_length=200)
    group: str = Field(min_length=1, max_length=100)
    features: dict[str, float] = Field(min_length=1, max_length=2000)


class DatasetCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    samples: list[SampleInput] = Field(min_length=4, max_length=5000)

    @model_validator(mode="after")
    def check_table(self):
        if len({sample.sample_id for sample in self.samples}) != len(self.samples):
            raise ValueError("sample_id values must be unique")
        groups = {sample.group for sample in self.samples}
        if groups != {"reference", "comparison"}:
            raise ValueError("group labels must be exactly 'reference' and 'comparison'")
        for group in groups:
            if sum(sample.group == group for sample in self.samples) < 2:
                raise ValueError(f"group {group!r} requires at least two samples")
        features = set(self.samples[0].features)
        if not features:
            raise ValueError("at least one feature is required")
        for sample in self.samples:
            if set(sample.features) != features:
                raise ValueError("every sample must contain the same feature names")
            if any(not isfinite(value) for value in sample.features.values()):
                raise ValueError(f"sample {sample.sample_id!r} contains a non-finite value")
        if len(self.samples) * len(features) > 1_000_000:
            raise ValueError("dataset exceeds the one million cell import limit")
        return self


class DatasetView(BaseModel):
    id: str
    workspace_id: str
    name: str
    format_version: str
    input_sha256: str
    sample_count: int
    feature_count: int
    groups: dict[str, int]
    quality: dict
    created_at: datetime


def quality_summary(samples: list[dict]) -> dict:
    groups: dict[str, int] = {}
    for sample in samples:
        groups[sample["group"]] = groups.get(sample["group"], 0) + 1
    return {
        "status": "passed",
        "sample_count": len(samples),
        "feature_count": len(samples[0]["features"]),
        "groups": groups,
        "missing_values": 0,
        "duplicate_sample_ids": 0,
        "checks": ["two groups", "at least two samples per group", "unique sample IDs", "complete finite numeric features"],
        "limitations": ["Independence, batch effects, normalization, units, organism, tissue, and identifier mapping require external review."],
    }
