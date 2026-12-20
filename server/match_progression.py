"""Clean-room hazard zone scheduling & round progression rules for ff7fs-android."""
from dataclasses import dataclass

HAZARD_TICK_INTERVAL_SEC = 1.5
BANGLE_ROUND_EXP_CURVE = (0, 60, 60, 80, 80, 80, 80)
MAX_MATCH_GIL = 9999


@dataclass(frozen=True)
class SafeZoneCircle:
    center_x: float
    center_y: float
    radius_cm: float


def interpolate_safe_zone(prev_zone: SafeZoneCircle, next_zone: SafeZoneCircle, alpha: float) -> SafeZoneCircle:
    """Linearly interpolate safe-zone center and radius for alpha in [0.0, 1.0]."""
    t = max(0.0, min(1.0, float(alpha)))
    return SafeZoneCircle(
        center_x=prev_zone.center_x + (next_zone.center_x - prev_zone.center_x) * t,
        center_y=prev_zone.center_y + (next_zone.center_y - prev_zone.center_y) * t,
        radius_cm=prev_zone.radius_cm + (next_zone.radius_cm - prev_zone.radius_cm) * t,
    )


def compute_hazard_ticks(outside_duration_sec: float, tick_damage: float) -> tuple[int, float]:
    """Return (tick_count, total_damage) using the 1.5s hazard tick interval."""
    if outside_duration_sec <= 0.0 or tick_damage <= 0.0:
        return 0, 0.0
    ticks = int(outside_duration_sec // HAZARD_TICK_INTERVAL_SEC)
    return ticks, round(ticks * float(tick_damage), 2)


def bangle_exp_for_round(round_index: int) -> int:
    """Return Bangle EXP awarded for 0-based round_index using (0, 60, 60, 80, 80, 80, 80)."""
    idx = max(0, int(round_index))
    if idx < len(BANGLE_ROUND_EXP_CURVE):
        return BANGLE_ROUND_EXP_CURVE[idx]
    return BANGLE_ROUND_EXP_CURVE[-1]


def clamp_match_gil(current_gil: int, delta: int) -> int:
    """Apply a Gil delta while enforcing [0, 9999] match limits."""
    return max(0, min(MAX_MATCH_GIL, int(current_gil) + int(delta)))
