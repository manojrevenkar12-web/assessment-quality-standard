"""Configuration loading. All tunable numbers live in configs/*.json, never in code."""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CONFIGS = ROOT / "configs"
RESULTS = ROOT / "results"


@cache
def load(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((CONFIGS / f"{name}.json").read_text())
    return data


def world_cfg() -> dict[str, Any]:
    return load("world")


def standard_cfg() -> dict[str, Any]:
    return load("standard")


def lab_cfg() -> dict[str, Any]:
    return load("lab")


def criteria_ids() -> list[str]:
    return [c["id"] for c in world_cfg()["criteria"]]
