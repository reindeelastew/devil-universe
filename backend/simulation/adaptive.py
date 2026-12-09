"""Temporal and budget-aware adaptive planetary resolution."""
from __future__ import annotations
from dataclasses import dataclass, field
import math

@dataclass
class AdaptiveResolutionPolicy:
    enabled: bool = True
    focus_latitude_deg: float = 0.0
    focus_longitude_deg: float = 0.0
    local_on_temperature_gradient_c: float = 8.0
    local_off_temperature_gradient_c: float = 4.0
    local_on_moisture_gradient: float = 0.25
    local_off_moisture_gradient: float = 0.12
    calm_steps_to_demote: int = 5
    calm_steps: int = 0
    evaluation_count: int = 0
    max_local_patches: int = 4
    max_micro_patches: int = 2
    compute_budget_units: int = 1600
    micro_refine_score: float = 2.0
    persistence_required: int = 2
    scan_all_cells: bool = True
    last_metrics: dict | None = None
    active_patch_ids: list[str] = field(default_factory=list)
    active_micro_patch_ids: list[str] = field(default_factory=list)
    cell_persistence: dict[str, int] = field(default_factory=dict)

    def __post_init__(self):
        if not -90 <= self.focus_latitude_deg <= 90 or not -180 <= self.focus_longitude_deg <= 180:
            raise ValueError("focus coordinates are out of range")
        if self.local_off_temperature_gradient_c >= self.local_on_temperature_gradient_c:
            raise ValueError("local-off temperature threshold must be below local-on threshold")
        if self.local_off_moisture_gradient >= self.local_on_moisture_gradient:
            raise ValueError("local-off moisture threshold must be below local-on threshold")
        if self.calm_steps_to_demote < 1 or self.max_local_patches < 1:
            raise ValueError("calm_steps_to_demote and max_local_patches must be positive")
        if self.max_micro_patches < 0 or self.compute_budget_units < 288:
            raise ValueError("micro limit must be non-negative and budget must cover regional grid")
        if self.persistence_required < 1 or self.micro_refine_score <= 0:
            raise ValueError("persistence and micro threshold must be positive")

    def cluster_candidates(self, candidates: list[dict], rows: int, columns: int) -> list[dict]:
        """8-neighbor components, wrapping longitude but never latitude."""
        lookup = {(x["regional_cell"]["row"], x["regional_cell"]["column"]): x for x in candidates}
        unseen = set(lookup)
        result = []
        while unseen:
            seed = min(unseen)
            unseen.remove(seed)
            stack, cells = [seed], []
            while stack:
                r, c = stack.pop()
                cells.append((r, c))
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        if not (dr or dc):
                            continue
                        nr, nc = r + dr, (c + dc) % columns
                        cell = (nr, nc)
                        if 0 <= nr < rows and cell in unseen:
                            unseen.remove(cell)
                            stack.append(cell)
            members = [lookup[cell] for cell in cells]
            weights = [max(0.001, float(x.get("score", 1.0))) for x in members]
            lat = sum(x["latitude_deg"] * w for x, w in zip(members, weights)) / sum(weights)
            sx = sum(math.sin(math.radians(x["longitude_deg"])) * w for x, w in zip(members, weights))
            cx = sum(math.cos(math.radians(x["longitude_deg"])) * w for x, w in zip(members, weights))
            result.append({
                "cells": [{"row": r, "column": c} for r, c in sorted(cells)],
                "cell_count": len(cells), "center_latitude_deg": lat,
                "center_longitude_deg": math.degrees(math.atan2(sx, cx)),
                "score": max(x.get("score", 0.0) for x in members),
                "mean_score": sum(x.get("score", 0.0) for x in members) / len(members),
            })
        return sorted(result, key=lambda x: (x["score"], x["cell_count"]), reverse=True)

    def to_dict(self) -> dict:
        return {
            "enabled": self.enabled,
            "mode": "whole_planet_scan" if self.scan_all_cells else "focused_scan",
            "focus": {"latitude_deg": self.focus_latitude_deg, "longitude_deg": self.focus_longitude_deg},
            "thresholds": {
                "local_on_temperature_gradient_c": self.local_on_temperature_gradient_c,
                "local_off_temperature_gradient_c": self.local_off_temperature_gradient_c,
                "local_on_moisture_gradient": self.local_on_moisture_gradient,
                "local_off_moisture_gradient": self.local_off_moisture_gradient,
                "calm_steps_to_demote": self.calm_steps_to_demote,
                "persistence_required": self.persistence_required,
                "micro_refine_score": self.micro_refine_score,
            },
            "compute_budget": {
                "budget_units": self.compute_budget_units,
                "max_local_patches": self.max_local_patches,
                "max_micro_patches": self.max_micro_patches,
                "cost_model": {"regional": 288, "local_patch": 64, "micro_patch": 256},
            },
            "active_patch_ids": list(self.active_patch_ids),
            "active_micro_patch_ids": list(self.active_micro_patch_ids),
            "tracked_cells": len(self.cell_persistence),
            "calm_steps": self.calm_steps,
            "evaluation_count": self.evaluation_count,
            "last_metrics": self.last_metrics,
        }
