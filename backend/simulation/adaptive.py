"""Automatic whole-planet adaptive resolution policy."""
from __future__ import annotations
from dataclasses import dataclass, field

@dataclass
class AdaptiveResolutionPolicy:
    """Scan the full regional grid and refine cells with local anomalies."""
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
    scan_all_cells: bool = True
    last_metrics: dict | None = None
    active_patch_ids: list[str] = field(default_factory=list)

    def __post_init__(self):
        if not -90 <= self.focus_latitude_deg <= 90:
            raise ValueError("focus latitude must be between -90 and 90")
        if not -180 <= self.focus_longitude_deg <= 180:
            raise ValueError("focus longitude must be between -180 and 180")
        if self.local_off_temperature_gradient_c >= self.local_on_temperature_gradient_c:
            raise ValueError("local-off temperature threshold must be below local-on threshold")
        if self.local_off_moisture_gradient >= self.local_on_moisture_gradient:
            raise ValueError("local-off moisture threshold must be below local-on threshold")
        if self.calm_steps_to_demote < 1:
            raise ValueError("calm_steps_to_demote must be at least 1")
        if self.max_local_patches < 1:
            raise ValueError("max_local_patches must be at least 1")

    def to_dict(self) -> dict:
        return {
            "enabled": self.enabled,
            "mode": "whole_planet_scan" if self.scan_all_cells else "focused_scan",
            "focus": {"latitude_deg": self.focus_latitude_deg,
                      "longitude_deg": self.focus_longitude_deg},
            "thresholds": {
                "local_on_temperature_gradient_c": self.local_on_temperature_gradient_c,
                "local_off_temperature_gradient_c": self.local_off_temperature_gradient_c,
                "local_on_moisture_gradient": self.local_on_moisture_gradient,
                "local_off_moisture_gradient": self.local_off_moisture_gradient,
                "calm_steps_to_demote": self.calm_steps_to_demote,
            },
            "max_local_patches": self.max_local_patches,
            "scan_all_cells": self.scan_all_cells,
            "active_patch_ids": list(self.active_patch_ids),
            "calm_steps": self.calm_steps,
            "evaluation_count": self.evaluation_count,
            "last_metrics": self.last_metrics,
        }
