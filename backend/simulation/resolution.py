"""Per-target adaptive resolution metadata (not a physics solver yet)."""
from dataclasses import dataclass
from enum import IntEnum


class ResolutionLevel(IntEnum):
    COARSE = 0
    MACRO = 1
    REGIONAL = 2
    LOCAL = 3
    MICRO = 4


NAMES = {
    ResolutionLevel.COARSE: "coarse",
    ResolutionLevel.MACRO: "macro",
    ResolutionLevel.REGIONAL: "regional",
    ResolutionLevel.LOCAL: "local",
    ResolutionLevel.MICRO: "micro",
}


@dataclass
class ResolutionRecord:
    target_id: str
    level: ResolutionLevel = ResolutionLevel.MACRO
    reason: str = "default_macro_state"


class ResolutionManager:
    """Track requested detail independently for each simulation target."""

    def __init__(self, target_ids=None):
        self._records = {
            target_id: ResolutionRecord(target_id)
            for target_id in (target_ids or [])
        }

    def register(self, target_id, level=ResolutionLevel.MACRO):
        if not target_id or target_id in self._records:
            raise ValueError("target_id must be non-empty and unique")
        self._records[target_id] = ResolutionRecord(target_id, ResolutionLevel(level))

    def get(self, target_id):
        """Return the resolution record for a registered target."""
        try:
            return self._records[target_id]
        except KeyError as exc:
            raise KeyError(f"unknown resolution target: {target_id}") from exc

    def set_level(self, target_id, level, reason):
        if target_id not in self._records:
            raise KeyError(f"unknown resolution target: {target_id}")
        if isinstance(level, str):
            matches = [key for key, value in NAMES.items() if value == level]
            if not matches:
                raise ValueError(f"unknown resolution level: {level}")
            level = matches[0]
        else:
            level = ResolutionLevel(level)
        if not reason or not reason.strip():
            raise ValueError("reason must be non-empty")
        record = self._records[target_id]
        record.level = level
        record.reason = reason
        return record

    def to_dict(self, target_id):
        record = self._records[target_id]
        return {
            "target_id": record.target_id,
            "level": NAMES[record.level],
            "level_index": int(record.level),
            "reason": record.reason,
            "physics_backend": {
                ResolutionLevel.COARSE: "coarse_aggregate_not_implemented",
                ResolutionLevel.MACRO: "macro_nbody",
                ResolutionLevel.REGIONAL: "regional_climate_grid",
                ResolutionLevel.LOCAL: "regional_climate_grid+local_patch",
                ResolutionLevel.MICRO: "regional_climate_grid+local_patch+micro_patch",
            }[record.level],
        }
