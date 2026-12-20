"""Clean-room authoritative combat & match validation rules for ff7fs-android."""
import math
import time
from dataclasses import dataclass, field

MAX_MUZZLE_OFFSET_CM = 500.0
FIRING_CONE_HALF_ANGLE_DEG = 10.0
FIRING_CONE_MIN_COS = math.cos(math.radians(FIRING_CONE_HALF_ANGLE_DEG))  # ~0.9848077
SPAWN_IMMUNITY_SECONDS = 5.0
MAX_INTERACT_DISTANCE_CM = 350.0


def _vec_sub(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vec_len(v: tuple[float, float, float]) -> float:
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def _vec_norm(v: tuple[float, float, float]) -> tuple[float, float, float] | None:
    length = _vec_len(v)
    if length < 1e-6:
        return None
    return (v[0] / length, v[1] / length, v[2] / length)


def _vec_dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


@dataclass
class ParticipantCombatState:
    player_id: int
    spawn_ts: float = 0.0
    gil: int = 0
    alive: bool = True


@dataclass
class MatchCombatSession:
    match_id: str
    participants: dict[int, ParticipantCombatState] = field(default_factory=dict)

    def record_spawn(self, player_id: int, now: float | None = None) -> None:
        ts = time.monotonic() if now is None else float(now)
        p = self.participants.setdefault(int(player_id), ParticipantCombatState(player_id=int(player_id)))
        p.spawn_ts = ts
        p.alive = True

    def is_spawn_protected(self, player_id: int, now: float | None = None) -> bool:
        p = self.participants.get(int(player_id))
        if p is None or p.spawn_ts <= 0.0:
            return False
        ts = time.monotonic() if now is None else float(now)
        return (ts - p.spawn_ts) < SPAWN_IMMUNITY_SECONDS


def validate_projectile_hit(
    muzzle_pos: tuple[float, float, float],
    fire_origin: tuple[float, float, float],
    aim_dir: tuple[float, float, float],
    impact_pos: tuple[float, float, float],
) -> tuple[bool, str]:
    """Validate muzzle-to-origin distance (<= 500 cm) and 10-degree firing cone."""
    muzzle_dist = _vec_len(_vec_sub(fire_origin, muzzle_pos))
    if muzzle_dist > MAX_MUZZLE_OFFSET_CM:
        return False, f"muzzle_offset_exceeded:{muzzle_dist:.1f}cm"

    aim_unit = _vec_norm(aim_dir)
    to_hit_unit = _vec_norm(_vec_sub(impact_pos, fire_origin))
    if aim_unit is None or to_hit_unit is None:
        return False, "degenerate_vector"

    cos_angle = _vec_dot(aim_unit, to_hit_unit)
    if cos_angle < FIRING_CONE_MIN_COS:
        return False, f"outside_10deg_cone:cos={cos_angle:.4f}"

    return True, "ok"


def validate_gil_interaction(
    session: MatchCombatSession,
    player_id: int,
    cost: int,
    player_pos: tuple[float, float, float],
    box_pos: tuple[float, float, float],
) -> tuple[bool, str]:
    """Ensure proximity (<= 350 cm) and sufficient Gil before deducting currency."""
    p = session.participants.get(int(player_id))
    if p is None or not p.alive:
        return False, "invalid_or_dead_player"
    if _vec_len(_vec_sub(player_pos, box_pos)) > MAX_INTERACT_DISTANCE_CM:
        return False, "out_of_range"
    if cost < 0 or p.gil < cost:
        return False, "insufficient_gil"
    p.gil -= int(cost)
    return True, "ok"
