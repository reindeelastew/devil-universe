"""Regional and local planetary environment models.

These are deliberately simplified, deterministic climate prototypes, not
general circulation models. Regional cells represent broad surface areas;
local patches refine one selected region without replacing the global grid.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math

SECONDS_PER_DAY = 86_400.0
DAYS_PER_YEAR = 365.25


@dataclass
class MicroPatch:
    """8x8 high-detail tile nested inside a local patch."""
    patch_id: str
    parent_y: int
    parent_x: int
    temperature_c: list[list[float]]
    elapsed_days: float = 0.0

    @classmethod
    def create(cls, patch_id, y, x, temperature, size=8):
        return cls(patch_id, y, x, [[temperature for _ in range(size)] for _ in range(size)])

    def advance_day(self, dt_days=1.0):
        old = self.temperature_c
        size = len(old)
        new = [[0.0] * size for _ in range(size)]
        for y in range(size):
            for x in range(size):
                n = (old[max(0,y-1)][x], old[min(size-1,y+1)][x],
                     old[y][max(0,x-1)], old[y][min(size-1,x+1)])
                new[y][x] = old[y][x] + 0.055 * dt_days * (sum(n)/4.0-old[y][x])
        self.temperature_c = new
        self.elapsed_days += dt_days

    def to_dict(self):
        flat = [v for row in self.temperature_c for v in row]
        return {"patch_id": self.patch_id, "parent_cell": {"y": self.parent_y, "x": self.parent_x},
                "grid_size": [len(self.temperature_c), len(self.temperature_c[0])],
                "elapsed_days": self.elapsed_days, "mean_temperature_c": sum(flat)/len(flat)}


@dataclass
class LocalPatch:
    patch_id: str
    center_latitude_deg: float
    center_longitude_deg: float
    temperature_c: list[list[float]]
    moisture: list[list[float]]
    elapsed_days: float = 0.0
    micro_patches: dict[str, MicroPatch] = field(default_factory=dict)

    @classmethod
    def from_region(cls, patch_id: str, latitude: float, longitude: float,
                    temperature: float, moisture: float, size: int = 8):
        return cls(patch_id, max(-90.0, min(90.0, float(latitude))),
                   ((float(longitude)+180.0)%360.0)-180.0,
                   [[temperature for _ in range(size)] for _ in range(size)],
                   [[moisture for _ in range(size)] for _ in range(size)])

    def add_micro_patch(self, patch_id: str, local_y: int = 4, local_x: int = 4):
        size = len(self.temperature_c)
        if not patch_id or patch_id in self.micro_patches:
            raise ValueError("micro patch id must be non-empty and unique")
        if not (0 <= local_y < size and 0 <= local_x < size):
            raise ValueError("micro patch parent cell is outside the local grid")
        micro = MicroPatch.create(patch_id, local_y, local_x, self.temperature_c[local_y][local_x])
        self.micro_patches[patch_id] = micro
        return micro

    def advance_day(self, solar_factor: float, dt_days: float = 1.0,
                    greenhouse_offset_c: float = 15.0, *, advance_micro: bool = False):
        size = len(self.temperature_c)
        old_t, old_m = self.temperature_c, self.moisture
        new_t, new_m = [[0.0]*size for _ in range(size)], [[0.0]*size for _ in range(size)]
        target = -18.0 + 48.0 * max(0.15, math.cos(math.radians(self.center_latitude_deg))) * solar_factor + greenhouse_offset_c
        for y in range(size):
            for x in range(size):
                n = (old_t[max(0,y-1)][x], old_t[min(size-1,y+1)][x],
                     old_t[y][max(0,x-1)], old_t[y][min(size-1,x+1)])
                new_t[y][x] = old_t[y][x] + 0.035*dt_days*(target-old_t[y][x]) + 0.025*dt_days*(sum(n)/4.0-old_t[y][x])
                evaporation = max(0.0,new_t[y][x]+5.0)*0.0008*dt_days
                condensation = max(0.0,old_m[y][x]+evaporation-0.72)*0.08*dt_days
                new_m[y][x] = max(0.0,min(1.0,old_m[y][x]+evaporation-condensation))
        self.temperature_c, self.moisture = new_t, new_m
        self.elapsed_days += dt_days
        if advance_micro:
            for micro in self.micro_patches.values():
                micro.advance_day(dt_days)
                y, x = micro.parent_y, micro.parent_x
                mean = sum(map(sum,micro.temperature_c))/64.0
                self.temperature_c[y][x] = 0.99*self.temperature_c[y][x] + 0.01*mean

    def to_dict(self):
        flat_t, flat_m = [v for row in self.temperature_c for v in row], [v for row in self.moisture for v in row]
        return {"patch_id": self.patch_id,
                "center": {"latitude_deg": self.center_latitude_deg, "longitude_deg": self.center_longitude_deg},
                "grid_size": [len(self.temperature_c),len(self.temperature_c[0])],
                "elapsed_days": self.elapsed_days, "temperature_c": self.temperature_c,
                "moisture": self.moisture, "mean_temperature_c": sum(flat_t)/len(flat_t),
                "mean_moisture": sum(flat_m)/len(flat_m),
                "micro_patches": {k:v.to_dict() for k,v in self.micro_patches.items()},
                "model": "local_surface_energy_water_balance_v2"}


@dataclass
class PlanetaryEnvironment:
    """A coarse regional climate grid plus optional nested local patches."""

    body_id: str
    radius_km: float = 6371.0
    axial_tilt_deg: float = 23.44
    albedo: float = 0.30
    greenhouse_offset_c: float = 15.0
    rows: int = 12
    columns: int = 24
    elapsed_days: float = 0.0
    temperature_c: list[list[float]] = field(default_factory=list)
    moisture: list[list[float]] = field(default_factory=list)
    local_patches: dict[str, LocalPatch] = field(default_factory=dict)
    coupling_diagnostics: dict = field(default_factory=lambda: {
        "feedback_count": 0, "last_temperature_delta_c": 0.0,
        "last_moisture_delta": 0.0, "cumulative_abs_temperature_delta_c": 0.0,
    })

    def __post_init__(self):
        if not self.temperature_c:
            self.temperature_c = []
            self.moisture = []
            for row in range(self.rows):
                latitude = -90.0 + (row + 0.5) * 180.0 / self.rows
                base = -18.0 + 48.0 * max(0.15, math.cos(math.radians(latitude))) + self.greenhouse_offset_c
                self.temperature_c.append([base for _ in range(self.columns)])
                self.moisture.append([0.45 for _ in range(self.columns)])
        self._validate()

    def _validate(self):
        if self.rows < 4 or self.columns < 8:
            raise ValueError("regional grid must be at least 4x8")
        if not 0.0 <= self.albedo <= 1.0:
            raise ValueError("albedo must be between 0 and 1")
        if self.radius_km <= 0 or not math.isfinite(self.radius_km):
            raise ValueError("radius_km must be finite and positive")

    def _nearest_cell(self, latitude: float, longitude: float) -> tuple[int, int]:
        lat = max(-90.0, min(90.0, latitude))
        lon = ((longitude + 180.0) % 360.0) - 180.0
        row = min(self.rows - 1, max(0, int((lat + 90.0) / 180.0 * self.rows)))
        col = int((lon + 180.0) / 360.0 * self.columns) % self.columns
        return row, col

    def add_local_patch(self, patch_id: str, latitude: float, longitude: float) -> LocalPatch:
        if not patch_id or patch_id in self.local_patches:
            raise ValueError("patch_id must be non-empty and unique")
        row, col = self._nearest_cell(latitude, longitude)
        patch = LocalPatch.from_region(
            patch_id, latitude, longitude,
            self.temperature_c[row][col], self.moisture[row][col],
        )
        self.local_patches[patch_id] = patch
        return patch

    def regional_metrics(self, latitude: float, longitude: float) -> dict:
        """Measure local anomaly against neighboring cells, not broad latitude bands."""
        row, col = self._nearest_cell(latitude, longitude)
        up, down = max(0, row - 1), min(self.rows - 1, row + 1)
        left, right = (col - 1) % self.columns, (col + 1) % self.columns
        center_t = self.temperature_c[row][col]
        center_m = self.moisture[row][col]
        neighbor_t = (self.temperature_c[up][col] + self.temperature_c[down][col]
                      + self.temperature_c[row][left] + self.temperature_c[row][right]) / 4.0
        neighbor_m = (self.moisture[up][col] + self.moisture[down][col]
                      + self.moisture[row][left] + self.moisture[row][right]) / 4.0
        return {
            "temperature_gradient_c": abs(center_t - neighbor_t),
            "moisture_gradient": abs(center_m - neighbor_m),
            "regional_cell": {"row": row, "column": col},
            "center_temperature_c": center_t,
            "neighbor_mean_temperature_c": neighbor_t,
            "center_moisture": center_m,
            "neighbor_mean_moisture": neighbor_m,
        }

    def scan_regional_anomalies(self) -> list[dict]:
        """Return every cell's local anomaly, sorted from strongest to weakest."""
        results = []
        for row in range(self.rows):
            latitude = -90.0 + (row + 0.5) * 180.0 / self.rows
            for col in range(self.columns):
                longitude = -180.0 + (col + 0.5) * 360.0 / self.columns
                metrics = self.regional_metrics(latitude, longitude)
                metrics.update({
                    "latitude_deg": latitude,
                    "longitude_deg": longitude,
                    "score": max(
                        metrics["temperature_gradient_c"] / 8.0,
                        metrics["moisture_gradient"] / 0.25,
                    ),
                })
                results.append(metrics)
        return sorted(results, key=lambda item: item["score"], reverse=True)

    def _couple_patch_to_region(self, patch: LocalPatch, dt_days: float,
                                solar_factor: float, *, advance_micro: bool = False) -> None:
        """Exchange boundary conditions and a small weighted sub-grid feedback."""
        row, col = self._nearest_cell(patch.center_latitude_deg, patch.center_longitude_deg)
        parent_t = self.temperature_c[row][col]
        parent_m = self.moisture[row][col]
        size = len(patch.temperature_c)
        boundary_strength = min(0.25, 0.08 * dt_days)
        for y in range(size):
            for x in range(size):
                if y in (0, size - 1) or x in (0, size - 1):
                    patch.temperature_c[y][x] += boundary_strength * (parent_t - patch.temperature_c[y][x])
                    patch.moisture[y][x] += boundary_strength * (parent_m - patch.moisture[y][x])
        patch.advance_day(solar_factor, dt_days, self.greenhouse_offset_c, advance_micro=advance_micro)
        local_t = sum(map(sum, patch.temperature_c)) / (size * size)
        local_m = sum(map(sum, patch.moisture)) / (size * size)
        weight = 0.02
        before_t = self.temperature_c[row][col]
        before_m = self.moisture[row][col]
        after_t = (1.0 - weight) * before_t + weight * local_t
        after_m = max(0.0, min(1.0, (1.0 - weight) * before_m + weight * local_m))
        self.temperature_c[row][col] = after_t
        self.moisture[row][col] = after_m
        delta_t = after_t - before_t
        delta_m = after_m - before_m
        self.coupling_diagnostics["feedback_count"] += 1
        self.coupling_diagnostics["last_temperature_delta_c"] = delta_t
        self.coupling_diagnostics["last_moisture_delta"] = delta_m
        self.coupling_diagnostics["cumulative_abs_temperature_delta_c"] += abs(delta_t)

    def advance(self, seconds: float, stellar_flux_w_m2: float = 1361.0, *, advance_local: bool = True, advance_micro: bool = False) -> None:
        if seconds < 0 or not math.isfinite(seconds):
            raise ValueError("seconds must be finite and non-negative")
        days = seconds / SECONDS_PER_DAY
        steps = max(1, math.ceil(days)) if days > 0 else 0
        dt_days = days / steps if steps else 0.0
        solar_factor = max(0.0, stellar_flux_w_m2 / 1361.0) * (1.0 - self.albedo) / 0.70
        for _ in range(steps):
            old_t = self.temperature_c
            old_m = self.moisture
            new_t = [[0.0] * self.columns for _ in range(self.rows)]
            new_m = [[0.0] * self.columns for _ in range(self.rows)]
            seasonal_phase = 2.0 * math.pi * ((self.elapsed_days % DAYS_PER_YEAR) / DAYS_PER_YEAR)
            declination = math.radians(self.axial_tilt_deg) * math.sin(seasonal_phase)
            for row in range(self.rows):
                latitude = math.radians(-90.0 + (row + 0.5) * 180.0 / self.rows)
                seasonal_insolation = max(0.08, math.cos(latitude - declination))
                target = -18.0 + 48.0 * seasonal_insolation * solar_factor + self.greenhouse_offset_c
                for col in range(self.columns):
                    left = (col - 1) % self.columns
                    right = (col + 1) % self.columns
                    up = max(0, row - 1)
                    down = min(self.rows - 1, row + 1)
                    neighbor_mean = (old_t[up][col] + old_t[down][col] + old_t[row][left] + old_t[row][right]) / 4.0
                    temperature = old_t[row][col] + 0.012 * dt_days * (target - old_t[row][col]) + 0.018 * dt_days * (neighbor_mean - old_t[row][col])
                    evaporation = max(0.0, temperature + 5.0) * 0.00012 * dt_days
                    condensation = max(0.0, old_m[row][col] + evaporation - 0.72) * 0.025 * dt_days
                    new_t[row][col] = temperature
                    new_m[row][col] = max(0.0, min(1.0, old_m[row][col] + evaporation - condensation))
            self.temperature_c = new_t
            self.moisture = new_m
            self.elapsed_days += dt_days
            if advance_local:
                for patch in self.local_patches.values():
                    self._couple_patch_to_region(patch, dt_days, solar_factor, advance_micro=advance_micro)

    def to_dict(self) -> dict:
        flat_t = [v for row in self.temperature_c for v in row]
        flat_m = [v for row in self.moisture for v in row]
        return {
            "body_id": self.body_id,
            "grid": {"rows": self.rows, "columns": self.columns},
            "elapsed_days": self.elapsed_days,
            "temperature_c": self.temperature_c,
            "moisture": self.moisture,
            "summary": {
                "mean_temperature_c": sum(flat_t) / len(flat_t),
                "min_temperature_c": min(flat_t),
                "max_temperature_c": max(flat_t),
                "mean_moisture": sum(flat_m) / len(flat_m),
            },
            "local_patches": {key: patch.to_dict() for key, patch in self.local_patches.items()},
            "coupling": {
                "regional_to_local": "weak boundary relaxation",
                "local_to_regional": "2% weighted parent-cell feedback",
                "strict_conservation": False,
                "diagnostics": dict(self.coupling_diagnostics),
            },
            "model": "regional_energy_water_balance_v2",
            "limitations": [
                "simplified energy and moisture balance",
                "no fluid-dynamical atmospheric circulation",
                "no oceans, topography, clouds, or chemistry yet",
            ],
        }
